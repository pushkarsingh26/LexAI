from pydantic import BaseModel, ConfigDict


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    version: str
    sha256: str
    source_url: str
    download_url: str
    legal_status: str
    verification_status: str
    source_metadata: dict


class SectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    provision_type: str
    provision_number: str
    heading: str
    text: str
    page_start: int | None
    page_end: int | None
    provenance: dict


class SectionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    provision_type: str
    provision_number: str
    heading: str
    page_start: int | None
    page_end: int | None
    chapter_number: str | None = None
    chapter_heading: str | None = None
    part_number: str | None = None
