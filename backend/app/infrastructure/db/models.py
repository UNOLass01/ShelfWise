from datetime import datetime, timezone
from sqlalchemy import (
    Boolean, Column, Integer, String, Text,
    ForeignKey, DateTime, UniqueConstraint,
)
from sqlalchemy.orm import relationship, DeclarativeBase
 
 
class Base(DeclarativeBase):
    pass
 
 
class ProductModel(Base):
    __tablename__ = "products"
 
    id          = Column(Integer, primary_key=True, autoincrement=True)
    sku         = Column(String(64), unique=True, nullable=False, index=True)
    name        = Column(String(255), nullable=False)
    category    = Column(String(128), nullable=False)
    description = Column(Text, default="")
    created_at  = Column(DateTime, default=datetime.now(timezone.utc))
 
    stock_items = relationship("StockItemModel", back_populates="product")
    scan_logs   = relationship("ScanLogModel", back_populates="product")
 
 
class LocationModel(Base):
    __tablename__ = "locations"
 
    id          = Column(Integer, primary_key=True, autoincrement=True)
    code        = Column(String(32), unique=True, nullable=False, index=True)
    aisle       = Column(String(16), nullable=False)
    shelf       = Column(String(16), nullable=False)
    bin         = Column(String(16), nullable=False)
    description = Column(String(255), default="")
 
    stock_items = relationship("StockItemModel", back_populates="location")
    scan_logs   = relationship("ScanLogModel", back_populates="location")
 
 
class StockItemModel(Base):
    __tablename__ = "stock_items"
    __table_args__ = (
        UniqueConstraint("product_id", "location_id", name="uq_product_location"),
    )
 
    id           = Column(Integer, primary_key=True, autoincrement=True)
    product_id   = Column(Integer, ForeignKey("products.id"), nullable=False)
    location_id  = Column(Integer, ForeignKey("locations.id"), nullable=False)
    quantity     = Column(Integer, nullable=False, default=0)
    last_updated = Column(DateTime, default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc))
 
    product  = relationship("ProductModel", back_populates="stock_items")
    location = relationship("LocationModel", back_populates="stock_items")
 
 
class ScanLogModel(Base):
    __tablename__ = "scan_logs"
    id             = Column(Integer, primary_key=True, autoincrement=True)
    product_id     = Column(Integer, ForeignKey("products.id"), nullable=True)
    location_id    = Column(Integer, ForeignKey("locations.id"), nullable=True)
    scanned_count  = Column(Integer, nullable=False)
    recognized_sku = Column(String(64), nullable=True)
    confidence     = Column(String(16), default="low")
    image_hash     = Column(String(64), nullable=True)
    barcode_detected = Column(Boolean, default=False)
    created_at     = Column(DateTime, default=datetime.now(timezone.utc))
 
    product  = relationship("ProductModel", back_populates="scan_logs")
    location = relationship("LocationModel", back_populates="scan_logs")