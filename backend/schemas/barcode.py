"""Barcode-related request/response schemas."""
from pydantic import BaseModel
from typing import Dict


class ProductDescRequest(BaseModel):
    product_desc: str


class DisposalRequest(BaseModel):
    name: str
    params: Dict[str, str]
