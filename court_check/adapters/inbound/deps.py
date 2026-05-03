from fastapi import Request

from court_check.application.extract_all_courts import ExtractAllCourtsUseCase


def get_extract_all_courts_use_case(request: Request) -> ExtractAllCourtsUseCase:
    uc = getattr(request.app.state, "extract_all_courts_use_case", None)
    if uc is None:
        raise RuntimeError(
            "extract_all_courts_use_case missing on app.state; "
            "wire it in create_app(...) at the composition root (e.g. main.py)."
        )
    return uc
