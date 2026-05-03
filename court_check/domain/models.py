from pydantic import BaseModel, Field


class CaseRow(BaseModel):
    """Single cause-list row from Lahore High Court HTML (field names match scraper output)."""

    justice: str = ""
    sequence_number: str = ""
    category: str = ""
    case_number: str = ""
    case_title: str = ""
    patitionar: str = Field("", description="Petitioner (spelling preserved from legacy scraper)")
    respondant: str = ""
    laywer: str = ""
    status: str = ""


class SindhCaseRow(BaseModel):
    """Single row from a Sindh Service Tribunal (PDF) cause list."""

    cause_list_date: str | None = Field(
        None, description="ISO date YYYY-MM-DD from the PDF banner or file name"
    )
    status: str = ""
    sequence_number: str = ""
    case_number: str = ""
    petitioner: str = ""
    respondent: str = ""
    advocates: str = ""
    detail_raw: str = ""
    source_pdf: str = ""


class CourtsExtractBundle(BaseModel):
    """Combined extraction payload for multiple courts."""

    lahore_high_court: list[CaseRow]
    sindh_high_court: list[SindhCaseRow]
