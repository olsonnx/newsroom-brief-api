from typing import Literal
from pydantic import BaseModel, Field

class AnalyzeRequest(BaseModel):
    source_name: str = Field(max_length=120, default="Nieznane źródło", description="nazwa źródła, np <<UM Warszawa>>")
    raw_text: str = Field(min_length=50, max_length=15000, description="surowy tekst komunikatu")
    
class BriefAnalysis(BaseModel):
    headline: str = Field(description="konkretny tytuł newsowy")
    radio_lead: str = Field(description="gotowy lead radiowy po polsku (2-3 zdania)")
    category: Literal["transport", "finanse", "inwestycje", "bezpieczenstwo", "polityka", "spoleczenstwo", "kultura", "inne"] = Field(description="wybierz dokładnie jedną pasującą kategorię")
    priority: int = Field(ge=1, le=5, description="oceń priorytet w skali od 1 do 5, gdzie 1 to najmniej ważne a 5 to najbardziej ważne")
    key_facts: list[str] = Field(description="od 3 do 5 twardych faktów z tekstu")
    extracted_numbers: list[str] = Field(description="wszystkie kluczowe liczby/kwoty/daty z tekstu")
    missing_info_or_pr_flags: list[str] = Field(description="brakujące info w komunikatach albo czy występuje PR'owe lanie wody")
    
class AnalyzeResponse(BaseModel):
    id: int
    source_name: str
    analysis: BriefAnalysis
    latency_ms: int