from ..adapter.request import Request
import re
import pandas as pd
from bs4 import BeautifulSoup

class LahoreHighCourt:
    def __init__(self, url: str):
        self.url = url
        self.request = Request(url)

    def extract_cases(self):
        response = self.request.get(self.url)
        soup = self.request.parse_response(response)
        return soup
    def extract_tables(self, soup: BeautifulSoup):
        tables = soup.find_all('table')
        return tables
    
    def extact_patitionar_respondant(self, cell:str):
        parts = re.split(r'\s+Vs\.?\s+', cell, flags=re.IGNORECASE)
        if len(parts) > 1:
            return parts[0].strip(), parts[1].strip()
        return cell.strip(), ''

    def _table_has_case_data_rows(self, table: BeautifulSoup) -> bool:
        tbody = table.find('tbody')
        rows_root = tbody if tbody is not None else table
        for row in rows_root.find_all('tr'):
            if len(row.find_all('td')) > 3:
                return True
        return False

    def _is_bench_header_table(self, table: BeautifulSoup) -> bool:
        """Banner table before each cause-list grid: one <th> with date, bench, justice, court."""
        if self._table_has_case_data_rows(table):
            return False
        th = table.find('th')
        if th is None:
            return False
        blob = th.get_text(separator=' ', strip=True)
        return bool(
            re.search(r'\bJustice\b', blob, re.I)
            or re.search(r'Chief\s+Justice', blob, re.I)
            or re.search(r'\bBench\b', blob, re.I)
        )

    # Bench banners: "Mr. Justice …", "Mrs. Justice …", bare "Justice …"; multiple per <th>.
    _JUSTICE_TITLE_RE = re.compile(
        r'(?:Mr\.|Mrs\.|Ms\.)?\s*Justice\s+',
        re.I,
    )

    def _find_all_justice_names_in_th_text(self, text: str) -> list[str]:
        blob = re.sub(r'\s+', ' ', text.strip())
        if not blob:
            return []
        # Court line is "[ … Block - Court N ]"; it often contains the word "Justice".
        if '[' in blob:
            blob = blob.split('[', 1)[0].strip()
        matches: list[str] = []
        for m in self._JUSTICE_TITLE_RE.finditer(blob):
            start = m.end()
            rest = blob[start:]
            nxt = self._JUSTICE_TITLE_RE.search(rest)
            bracket = rest.find('[')
            ends = [len(rest)]
            if nxt is not None:
                ends.append(nxt.start())
            if bracket != -1:
                ends.append(bracket)
            end = min(ends)
            name = rest[:end].strip(' ,.;')
            if name:
                matches.append(m.group(0).strip() + ' ' + name)
        return matches

    def extract_justice_from_bench_header_table(self, table: BeautifulSoup) -> str:
        th = table.find('th')
        if th is None:
            return ''
        raw = th.get_text(separator='\n', strip=True)
        lines = [re.sub(r'\s+', ' ', ln).strip() for ln in raw.splitlines() if ln.strip()]
        chief_line: str | None = None
        for line in lines:
            if line.lower() == 'the chief justice':
                chief_line = line
        named_justices = self._find_all_justice_names_in_th_text(raw)
        if named_justices:
            body = '; '.join(named_justices)
            if chief_line:
                return f'{chief_line}; {body}'
            return body
        return chief_line or ''

    def extract_case_tables(self, tables: list[BeautifulSoup]):
        cases = []
        current_justice = ''
        for table in tables[3:]:
            if self._is_bench_header_table(table):
                parsed = self.extract_justice_from_bench_header_table(table)
                if parsed:
                    current_justice = parsed
                continue
            tbody = table.find('tbody')
            rows_root = tbody if tbody is not None else table
            table_body = rows_root.find_all('tr')
            for row in table_body:
                cells = row.find_all('td')
                if len(cells) > 3:
                    sequence_number = cells[0].text.strip()
                    category = cells[1].text.strip()
                    case_number = cells[2].text.strip()
                    case_title = cells[3].text.strip()
                    patitionar, respondant = self.extact_patitionar_respondant(case_title)
                    laywer = cells[4].text.strip()
                    status = cells[5].text.strip()
                    case_data = {
                        'justice': current_justice,
                        'sequence_number': sequence_number,
                        'category': category,
                        'case_number': case_number,
                        'case_title': case_title,
                        'patitionar': patitionar,
                        'respondant': respondant,
                        'laywer': laywer,
                        'status': status
                    }
                    cases.append(case_data)
        return cases
    
    def convert_to_csv(self, cases: list[dict]):
        df = pd.DataFrame(cases)
        df.to_csv('cases.csv', index=False)
    
    def main(self):
        soup = self.extract_cases()
        tables = self.extract_tables(soup)
        cases = self.extract_case_tables(tables)
        return cases
    
if __name__ == "__main__":
    lahore_high_court = LahoreHighCourt("https://data.lhc.gov.pk/dynamic/cause_list_regular_result.php?weekDay=&courtName=All%20Courts&color=All&location=All&bench=&caseNumber=&lawyerCode=&lawyerName=&partyName=&lawyer_cnic=&lawyer_mobile=&t=1777736023959")
    cases = lahore_high_court.main()
    lahore_high_court.convert_to_csv(cases)