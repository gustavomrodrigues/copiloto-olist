from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {str: Text}


class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(primary_key=True)
    customer_unique_id: Mapped[str]
    customer_city: Mapped[str]
    customer_state: Mapped[str]


class Order(Base):
    __tablename__ = "orders"

    order_id: Mapped[str] = mapped_column(primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"))
    order_status: Mapped[str]
    order_purchase_timestamp: Mapped[datetime]
    order_delivered_customer_date: Mapped[datetime | None]
    order_estimated_delivery_date: Mapped[datetime]


class OrderItem(Base):
    __tablename__ = "order_items"

    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.order_id"), primary_key=True
    )
    order_item_id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[str]
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    freight_value: Mapped[Decimal] = mapped_column(Numeric(10, 2))


class OrderReview(Base):
    __tablename__ = "order_reviews"
    __table_args__ = (
        CheckConstraint("review_score BETWEEN 1 AND 5", name="nota_de_1_a_5"),
    )

    review_id: Mapped[str] = mapped_column(primary_key=True)
    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.order_id"), primary_key=True
    )
    review_score: Mapped[int]
    review_comment_title: Mapped[str | None]
    review_comment_message: Mapped[str | None]
    review_creation_date: Mapped[datetime]
