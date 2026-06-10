from dataclasses import dataclass

@dataclass
class Location:
    id: int | None
    code: str          
    aisle: str
    shelf: str
    bin: str
    description: str = ""

    def full_label(self) -> str:
        return f"Aisle {self.aisle}, Shelf {self.shelf}, Bin {self.bin}"