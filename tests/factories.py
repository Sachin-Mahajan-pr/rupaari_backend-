"""FactoryBoy fixtures for RUPAARI models."""
import factory
from django.utils import timezone
from apps.accounts.models import User
from apps.catalog.models import Collection, Media, Product, ProductStatus, StockModel, Variant, ZariType
from apps.customers.models import Address
from apps.inventory.models import Inventory
from apps.orders.models import FulfilmentStatus, Order, OrderItem, OrderStatus, PaymentStatus
from apps.pricing.models import Coupon, CouponType


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    phone = factory.Sequence(lambda n: f"+919800000{n:03d}")
    email = factory.Sequence(lambda n: f"shopper{n}@rupaari.com")
    full_name = factory.Faker("name")
    phone_verified = True
    is_active = True


class CollectionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Collection

    title = factory.Sequence(lambda n: f"Heritage Collection {n}")
    slug = factory.Sequence(lambda n: f"heritage-collection-{n}")
    story = "Ancient South Indian weave legacy."
    is_active = True


class ProductFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Product

    title = factory.Sequence(lambda n: f"Kanjivaram Saree {n}")
    slug = factory.Sequence(lambda n: f"kanjivaram-saree-{n}")
    short_line = "A woven poetry of gold and silk."
    description = "Masterpiece woven on pit loom."
    story = "Story of loom masters."
    weave = "Kanjivaram Korvai"
    region = "Kanchipuram, Tamil Nadu"
    zari_type = ZariType.REAL
    primary_color = "Maroon"
    secondary_color = "Gold"
    weight_g = 800
    status = ProductStatus.LIVE
    stock_model = StockModel.ONE_OF_ONE


class VariantFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Variant

    product = factory.SubFactory(ProductFactory)
    sku = factory.Sequence(lambda n: f"SKU-TEST-{n:04d}")
    color_name = "Maroon"
    color_hex = "#5A1520"
    mrp_paise = 4000000
    price_paise = 3500000
    gst_rate = 5.00
    hsn_code = "5007"


class InventoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Inventory

    variant = factory.SubFactory(VariantFactory)
    on_hand = 1
    reserved = 0
    reorder_level = 1


class AddressFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Address

    user = factory.SubFactory(UserFactory)
    name = factory.Faker("name")
    phone = factory.LazyAttribute(lambda o: o.user.phone)
    line1 = "10 Temple Street"
    city = "Chennai"
    state = "Tamil Nadu"
    pincode = "600001"
    country = "India"
    is_default = True


class OrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Order

    order_no = factory.Sequence(lambda n: f"RUP-2027-{n:06d}")
    user = factory.SubFactory(UserFactory)
    status = OrderStatus.DRAFT
    payment_status = PaymentStatus.UNPAID
    fulfilment_status = FulfilmentStatus.UNFULFILLED
    subtotal = 3500000
    discount = 0
    shipping = 0
    cod_fee = 0
    tax = 166666
    total = 3500000
    shipping_address = {
        "name": "Priya Nair",
        "phone": "+919876543210",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600001",
    }

