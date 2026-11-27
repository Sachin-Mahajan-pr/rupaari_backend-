"""Comprehensive database seeding management command for RUPAARI.
Creates:
- Staff roles and users for each role
- Global site settings and feature flags
- 7 Launch collections
- 30 Authentic South Indian silk sarees with variants, media, and inventory
- Coupons and discount rules
- Sample orders across state machine statuses
"""

from datetime import timedelta

from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import (
    Collection,
    FabricCategory,
    KurtiLength,
    Media,
    NeckStyle,
    Product,
    ProductCollection,
    ProductStatus,
    ProductType,
    SleeveType,
    StockModel,
    Variant,
    ZariType,
)
from apps.core.models import FeatureFlag, SiteSettings
from apps.customers.models import Address
from apps.inventory.models import Inventory
from apps.orders.models import (
    FulfilmentStatus,
    Order,
    OrderStatus,
    PaymentStatus,
)
from apps.orders.services import generate_invoice_for_order
from apps.pricing.models import Coupon, CouponType


class Command(BaseCommand):
    help = "Seeds database with 30 realistic sarees, collections, staff accounts, coupons, and sample orders."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Starting RUPAARI database seeding..."))

        # 1. Staff Groups & Roles
        self.stdout.write("1. Creating staff roles and accounts...")
        roles = ["Owner", "Manager", "Catalogue", "Operations", "Support", "Marketing", "Finance"]
        groups = {}
        for role in roles:
            g, _ = Group.objects.get_or_create(name=role)
            groups[role] = g

        staff_users = [
            ("Owner", "+919840000001", "owner@rupaari.com", "Ananya Sundaram (Owner)", True),
            ("Manager", "+919840000002", "manager@rupaari.com", "Rajeshwari Iyer (Manager)", False),
            (
                "Catalogue",
                "+919840000003",
                "catalog@rupaari.com",
                "Meera Nambiar (Catalogue Lead)",
                False,
            ),
            (
                "Operations",
                "+919840000004",
                "ops@rupaari.com",
                "Karthik Subramanian (Operations)",
                False,
            ),
            (
                "Support",
                "+919840000005",
                "care@rupaari.com",
                "Deepa Raghavan (Customer Care)",
                False,
            ),
            (
                "Marketing",
                "+919840000006",
                "marketing@rupaari.com",
                "Sneha Rao (Marketing Lead)",
                False,
            ),
            (
                "Finance",
                "+919840000007",
                "finance@rupaari.com",
                "Venkat Raman (Finance Lead)",
                False,
            ),
        ]

        for role_name, phone, email, name, is_super in staff_users:
            user, created = User.objects.get_or_create(
                phone=phone,
                defaults={
                    "email": email,
                    "full_name": name,
                    "is_staff": True,
                    "is_superuser": is_super,
                    "phone_verified": True,
                },
            )
            user.set_password("Rupaari@2026!")
            user.groups.add(groups[role_name])
            user.save()

        # 2. SiteSettings & Feature Flags
        self.stdout.write("2. Configuring SiteSettings and Feature Flags...")
        settings_obj = SiteSettings.get_settings()
        settings_obj.return_window_days = 7
        settings_obj.free_shipping_threshold_paise = 500000  # ₹5,000
        settings_obj.default_shipping_fee_paise = 25000  # ₹250
        settings_obj.cod_max_limit_paise = 5000000  # ₹50,000
        settings_obj.cod_fee_paise = 15000  # ₹150
        settings_obj.reservation_minutes = 15
        settings_obj.save()

        FeatureFlag.objects.get_or_create(
            name="customer_reviews",
            defaults={"is_active": False, "description": "Verified buyer reviews"},
        )
        FeatureFlag.objects.get_or_create(
            name="consultations",
            defaults={"is_active": False, "description": "Stylist video booking"},
        )

        # 3. Launch Collections
        self.stdout.write("3. Creating Launch Collections (Sarees & Ready-to-Wear)...")
        collections_data = [
            (
                "kanjivaram-heritage",
                "Kanjivaram Heritage",
                "Woven in the temple city of Kanchipuram using pure mulberry silk and silver-gilded zari.",
                1,
            ),
            (
                "mysore-silk",
                "Mysore Silk",
                "Pure crepe silk sarees known for their featherlight drape and regal golden borders.",
                2,
            ),
            (
                "pochampally-ikat",
                "Pochampally Ikat",
                "Centuries-old tie-and-dye geometric mastery from Bhoodan Pochampally.",
                3,
            ),
            (
                "gadwal-narayanpet",
                "Gadwal / Narayanpet / Dharmavaram",
                "Contrast temple korvai borders and rich pallus from Telangana and Andhra Pradesh.",
                4,
            ),
            (
                "kerala-kasavu",
                "Kerala Kasavu & Set-Mundu",
                "Unbleached cream cotton and golden zari weave celebrating sacred Onam heritage.",
                5,
            ),
            (
                "uppada-jamdani",
                "Uppada / Venkatagiri / Mangalagiri",
                "Finest translucent jamdani weaves and crisp Nizam borders.",
                6,
            ),
            (
                "bridal-edit",
                "Bridal Edit",
                "Curated masterwork wedding trousseau sarees passing through generations.",
                7,
            ),
            (
                "everyday-kurtis",
                "Kurtis & Ready-to-Wear",
                "Artisan handblock mul cottons, flowing Chanderi silks, and tailored ethnic silhouettes for modern elegance.",
                8,
            ),
        ]

        col_objs = {}
        for slug, title, story, order in collections_data:
            c, _ = Collection.objects.get_or_create(
                slug=slug,
                defaults={"title": title, "story": story, "sort_order": order, "is_active": True},
            )
            col_objs[slug] = c

        # 4. 30 Realistic Silk Sarees Data
        self.stdout.write("4. Creating 30 Realistic South Indian Silk Sarees...")
        sarees = [
            # Kanjivaram (1-10)
            {
                "title": "Kanjivaram Korvai Temple Border Saree in Deep Crimson Maroon",
                "slug": "kanjivaram-korvai-crimson-maroon",
                "short_line": "A sacred communion of crimson silk and pure gold tested zari.",
                "collection": "kanjivaram-heritage",
                "weave": "Kanjivaram Korvai",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.REAL,
                "primary_color": "Maroon",
                "secondary_color": "Antique Gold",
                "weight_g": 850,
                "price": 3850000,
                "mrp": 4500000,
                "sku": "RUP-KAN-001",
                "motifs": "Mayil (Peacock) & Rudraksham",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Checks & Buttis Pure Silk in Emerald Forest Green",
                "slug": "kanjivaram-checks-emerald-green",
                "short_line": "Intricate kottadi checks woven with master loom finesse.",
                "collection": "kanjivaram-heritage",
                "weave": "Kanjivaram Handloom",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.REAL,
                "primary_color": "Emerald Green",
                "secondary_color": "Ruby Red",
                "weight_g": 820,
                "price": 4200000,
                "mrp": 4800000,
                "sku": "RUP-KAN-002",
                "motifs": "Muthu Kattam (Pearl Checks) & Kamalam (Lotus)",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Dual-Tone Peacock Blue & Purple Brocade",
                "slug": "kanjivaram-dual-tone-peacock-blue",
                "short_line": "Shimmering shot-silk capturing twilight in temple courtyards.",
                "collection": "kanjivaram-heritage",
                "weave": "Kanjivaram Brocade",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.REAL,
                "primary_color": "Peacock Blue",
                "secondary_color": "Royal Purple",
                "weight_g": 890,
                "price": 4950000,
                "mrp": 5500000,
                "sku": "RUP-KAN-003",
                "motifs": "Yali & Annapakshi",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Pure Zari Tissue Bridal Saree in Warm Copper Gold",
                "slug": "kanjivaram-tissue-copper-gold",
                "short_line": "Spun with pure silver gilded warps for divine bridal radiance.",
                "collection": "bridal-edit",
                "weave": "Kanjivaram Tissue",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.REAL,
                "primary_color": "Copper Gold",
                "secondary_color": "Crimson",
                "weight_g": 950,
                "price": 8900000,
                "mrp": 9800000,
                "sku": "RUP-KAN-004",
                "motifs": "Tree of Life & Floral Jaal",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Vaira Oosi Saree in Mustard Yellow & Rani Pink",
                "slug": "kanjivaram-vaira-oosi-mustard",
                "short_line": "Diamond needle stripes woven in the rhythm of master artisans.",
                "collection": "kanjivaram-heritage",
                "weave": "Vaira Oosi Kanjivaram",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.TESTED,
                "primary_color": "Mustard Yellow",
                "secondary_color": "Rani Pink",
                "weight_g": 810,
                "price": 3450000,
                "mrp": 3900000,
                "sku": "RUP-KAN-005",
                "motifs": "Vaira Oosi (Diamond Needle)",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Muted Sage Green Silk with Rose Gold Border",
                "slug": "kanjivaram-sage-green-rose-gold",
                "short_line": "Contemporary understatement meeting timeless temple architecture.",
                "collection": "kanjivaram-heritage",
                "weave": "Kanjivaram Korvai",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.TESTED,
                "primary_color": "Sage Green",
                "secondary_color": "Rose Gold",
                "weight_g": 780,
                "price": 3100000,
                "mrp": 3600000,
                "sku": "RUP-KAN-006",
                "motifs": "Paisley & Chakram",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Midnight Black Silk Saree with Ganga Jamuna Border",
                "slug": "kanjivaram-midnight-black-ganga-jamuna",
                "short_line": "Dramatic contrast borders in sacred turmeric and sindoor red.",
                "collection": "kanjivaram-heritage",
                "weave": "Ganga Jamuna Kanjivaram",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.REAL,
                "primary_color": "Midnight Black",
                "secondary_color": "Turmeric & Sindoor",
                "weight_g": 840,
                "price": 4400000,
                "mrp": 5000000,
                "sku": "RUP-KAN-007",
                "motifs": "Gopuram Temple Border",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Pastel Lavender Silk with Silver Brocade Pallu",
                "slug": "kanjivaram-pastel-lavender-silver",
                "short_line": "Delicate morning whispers spun in pure mulberry yarns.",
                "collection": "kanjivaram-heritage",
                "weave": "Kanjivaram Handloom",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.TESTED,
                "primary_color": "Lavender",
                "secondary_color": "Silver",
                "weight_g": 790,
                "price": 3250000,
                "mrp": 3800000,
                "sku": "RUP-KAN-008",
                "motifs": "Floral Vines & Silver Buttas",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Traditional Kooraikattu Muhurtham 9 Yards",
                "slug": "kanjivaram-traditional-9-yards-muhurtham",
                "short_line": "The heirloom madisar nine yards for the sacred wedding ritual.",
                "collection": "bridal-edit",
                "weave": "Kanjivaram Madisar",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.REAL,
                "primary_color": "Arakku (Deep Maroon)",
                "secondary_color": "Gold",
                "weight_g": 1100,
                "price": 6800000,
                "mrp": 7500000,
                "sku": "RUP-KAN-009",
                "motifs": "Temple Korvai & Mango Buttas",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kanjivaram Vintage Rust Silk with Gilded Floral Jaal",
                "slug": "kanjivaram-vintage-rust-silk",
                "short_line": "Earthy heritage hues echoing Chola bronzes and temple stone.",
                "collection": "kanjivaram-heritage",
                "weave": "Kanjivaram Brocade",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.REAL,
                "primary_color": "Rust Orange",
                "secondary_color": "Antique Gold",
                "weight_g": 830,
                "price": 3950000,
                "mrp": 4600000,
                "sku": "RUP-KAN-010",
                "motifs": "Floral Jaal & Peacocks",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            # Mysore Silk (11-15)
            {
                "title": "Mysore Pure Crepe Silk Saree in Royal Sapphire Blue",
                "slug": "mysore-crepe-sapphire-blue",
                "short_line": "Liquid drape of pure crepe silk adorned with minimal gold zari.",
                "collection": "mysore-silk",
                "weave": "Mysore Crepe Silk",
                "region": "Mysore, Karnataka",
                "zari_type": ZariType.REAL,
                "primary_color": "Sapphire Blue",
                "secondary_color": "Gold",
                "weight_g": 520,
                "price": 1850000,
                "mrp": 2200000,
                "sku": "RUP-MYS-001",
                "motifs": "Kasuti Geometric Accents",
                "stock_model": StockModel.MULTI,
            },
            {
                "title": "Mysore Crepe Silk with Rich Zari Pallu in Plum Purple",
                "slug": "mysore-crepe-plum-purple",
                "short_line": "Effortless festive elegance with featherlight breathability.",
                "collection": "mysore-silk",
                "weave": "Mysore Crepe Silk",
                "region": "Mysore, Karnataka",
                "zari_type": ZariType.REAL,
                "primary_color": "Plum Purple",
                "secondary_color": "Gold",
                "weight_g": 510,
                "price": 1950000,
                "mrp": 2350000,
                "sku": "RUP-MYS-002",
                "motifs": "Delicate Zari Border",
                "stock_model": StockModel.MULTI,
            },
            {
                "title": "Mysore Crepe Printed Silk in Olive Green & Ochre",
                "slug": "mysore-crepe-printed-olive-green",
                "short_line": "Artisan hand-block motifs on soft, fluid crepe silk.",
                "collection": "mysore-silk",
                "weave": "Mysore Printed Crepe",
                "region": "Mysore, Karnataka",
                "zari_type": ZariType.TESTED,
                "primary_color": "Olive Green",
                "secondary_color": "Ochre Yellow",
                "weight_g": 480,
                "price": 1550000,
                "mrp": 1850000,
                "sku": "RUP-MYS-003",
                "motifs": "Botanical Block Motifs",
                "stock_model": StockModel.MULTI,
            },
            {
                "title": "Mysore Silk Heritage Red Muhurtham Crepe with Broad Border",
                "slug": "mysore-heritage-red-muhurtham",
                "short_line": "Vibrant festive red paired with opulent 2-inch pure gold borders.",
                "collection": "bridal-edit",
                "weave": "Mysore Crepe Silk",
                "region": "Mysore, Karnataka",
                "zari_type": ZariType.REAL,
                "primary_color": "Sindoor Red",
                "secondary_color": "Pure Gold",
                "weight_g": 560,
                "price": 2450000,
                "mrp": 2900000,
                "sku": "RUP-MYS-004",
                "motifs": "Solid Gold Zari Border",
                "stock_model": StockModel.MULTI,
            },
            {
                "title": "Mysore Crepe Pastel Peach Silk with Champagne Zari",
                "slug": "mysore-crepe-pastel-peach",
                "short_line": "Gentle pastel charm crafted for warm daytime celebrations.",
                "collection": "mysore-silk",
                "weave": "Mysore Crepe Silk",
                "region": "Mysore, Karnataka",
                "zari_type": ZariType.TESTED,
                "primary_color": "Peach",
                "secondary_color": "Champagne Gold",
                "weight_g": 500,
                "price": 1780000,
                "mrp": 2100000,
                "sku": "RUP-MYS-005",
                "motifs": "Minimal Ribbed Edge",
                "stock_model": StockModel.MULTI,
            },
            # Pochampally Ikat (16-19)
            {
                "title": "Pochampally Handwoven Double Ikat Silk Saree in Emerald & Black",
                "slug": "pochampally-double-ikat-emerald-black",
                "short_line": "Symmetric geometric poetry woven through tie-and-dye warp and weft.",
                "collection": "pochampally-ikat",
                "weave": "Pochampally Double Ikat",
                "region": "Bhoodan Pochampally, Telangana",
                "zari_type": ZariType.TESTED,
                "primary_color": "Emerald Green",
                "secondary_color": "Raven Black",
                "weight_g": 610,
                "price": 1680000,
                "mrp": 2000000,
                "sku": "RUP-POC-001",
                "motifs": "Geometric Rhombus & Diamond",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Pochampally Silk Cotton Saree in Turmeric Yellow & Cobalt",
                "slug": "pochampally-silk-cotton-turmeric-cobalt",
                "short_line": "Lightweight festive drape woven by master cluster weavers.",
                "collection": "pochampally-ikat",
                "weave": "Pochampally Sico",
                "region": "Bhoodan Pochampally, Telangana",
                "zari_type": ZariType.IMITATION,
                "primary_color": "Turmeric Yellow",
                "secondary_color": "Cobalt Blue",
                "weight_g": 550,
                "price": 1120000,
                "mrp": 1400000,
                "sku": "RUP-POC-002",
                "motifs": "Chevron & Ikat Waves",
                "stock_model": StockModel.MULTI,
            },
            {
                "title": "Pochampally Telia Rumal Heritage Silk Saree in Crimson & Cream",
                "slug": "pochampally-telia-rumal-crimson-cream",
                "short_line": "The historic oil-treated ikat tradition preserved in rich silk.",
                "collection": "pochampally-ikat",
                "weave": "Telia Rumal Ikat",
                "region": "Pochampally, Telangana",
                "zari_type": ZariType.TESTED,
                "primary_color": "Crimson",
                "secondary_color": "Cream",
                "weight_g": 640,
                "price": 2250000,
                "mrp": 2700000,
                "sku": "RUP-POC-003",
                "motifs": "Traditional Telia Rumal Grid",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Pochampally Pastel Mint & Silver Ikat Pure Silk",
                "slug": "pochampally-pastel-mint-silver",
                "short_line": "Modern pastel hues meeting centuries of geometric precision.",
                "collection": "pochampally-ikat",
                "weave": "Pochampally Ikat",
                "region": "Bhoodan Pochampally, Telangana",
                "zari_type": ZariType.TESTED,
                "primary_color": "Mint Green",
                "secondary_color": "Silver Grey",
                "weight_g": 590,
                "price": 1490000,
                "mrp": 1800000,
                "sku": "RUP-POC-004",
                "motifs": "Geometric Steps & Flowers",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            # Gadwal / Narayanpet / Dharmavaram (20-23)
            {
                "title": "Gadwal Pure Silk Saree with Contrast Korvai Temple Border",
                "slug": "gadwal-pure-silk-korvai-temple",
                "short_line": "Cotton-light body joined to opulent silk and zari border by master kuttu.",
                "collection": "gadwal-narayanpet",
                "weave": "Gadwal Kuttu Handloom",
                "region": "Gadwal, Telangana",
                "zari_type": ZariType.REAL,
                "primary_color": "Beige",
                "secondary_color": "Crimson Maroon",
                "weight_g": 680,
                "price": 2650000,
                "mrp": 3100000,
                "sku": "RUP-GAD-001",
                "motifs": "Kumbham Temple Border",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Narayanpet Handloom Silk Saree in Traditional Forest Green",
                "slug": "narayanpet-handloom-forest-green",
                "short_line": "Distinctive double borders and checked body woven for festive devotion.",
                "collection": "gadwal-narayanpet",
                "weave": "Narayanpet Handloom",
                "region": "Narayanpet, Telangana",
                "zari_type": ZariType.TESTED,
                "primary_color": "Forest Green",
                "secondary_color": "Turmeric Gold",
                "weight_g": 620,
                "price": 1280000,
                "mrp": 1550000,
                "sku": "RUP-NAR-001",
                "motifs": "Temple Chevron Border",
                "stock_model": StockModel.MULTI,
            },
            {
                "title": "Dharmavaram Heavy Brocade Silk Saree in Royal Carmine",
                "slug": "dharmavaram-heavy-brocade-carmine",
                "short_line": "Opulent Andhra bridal weave embellished with floral zari arabesques.",
                "collection": "bridal-edit",
                "weave": "Dharmavaram Brocade",
                "region": "Dharmavaram, Andhra Pradesh",
                "zari_type": ZariType.REAL,
                "primary_color": "Carmine Red",
                "secondary_color": "Antique Gold",
                "weight_g": 870,
                "price": 4150000,
                "mrp": 4800000,
                "sku": "RUP-DHA-001",
                "motifs": "Peacock & Floral Jaal",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Gadwal Sico Saree in Indigo Blue with Coral Pink Border",
                "slug": "gadwal-sico-indigo-coral",
                "short_line": "The breathable grace of fine sico handloom for daytime soirees.",
                "collection": "gadwal-narayanpet",
                "weave": "Gadwal Sico",
                "region": "Gadwal, Telangana",
                "zari_type": ZariType.TESTED,
                "primary_color": "Indigo Blue",
                "secondary_color": "Coral Pink",
                "weight_g": 530,
                "price": 1390000,
                "mrp": 1700000,
                "sku": "RUP-GAD-002",
                "motifs": "Zari Mango Buttas",
                "stock_model": StockModel.MULTI,
            },
            # Kerala Kasavu (24-26)
            {
                "title": "Kerala Kasavu Pure Golden Tissue Saree with Temple Kara",
                "slug": "kerala-kasavu-golden-tissue-kara",
                "short_line": "Spun with Kerala’s golden sunset on unbleached sacred cream warps.",
                "collection": "kerala-kasavu",
                "weave": "Kerala Kasavu Handloom",
                "region": "Balaramapuram, Kerala",
                "zari_type": ZariType.REAL,
                "primary_color": "Cream",
                "secondary_color": "Pure Gold",
                "weight_g": 540,
                "price": 1450000,
                "mrp": 1800000,
                "sku": "RUP-KAS-001",
                "motifs": "Temple Kara & Peacock Feather",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Kerala Kasavu Set-Mundu Handloom in Off-White & Antique Zari",
                "slug": "kerala-kasavu-set-mundu-handloom",
                "short_line": "Two-piece traditional set mundu woven for auspicious ceremonies.",
                "collection": "kerala-kasavu",
                "weave": "Balaramapuram Handloom",
                "region": "Balaramapuram, Kerala",
                "zari_type": ZariType.TESTED,
                "primary_color": "Off-White",
                "secondary_color": "Antique Gold",
                "weight_g": 510,
                "price": 890000,
                "mrp": 1100000,
                "sku": "RUP-KAS-002",
                "motifs": "Geometric Zari Bands",
                "stock_model": StockModel.MULTI,
            },
            {
                "title": "Kerala Kasavu Hand-Painted Mural Saree with Krishna Motifs",
                "slug": "kerala-kasavu-hand-painted-mural",
                "short_line": "Traditional Kerala temple mural artwork painted on Kasavu silk.",
                "collection": "kerala-kasavu",
                "weave": "Kasavu Silk Handloom",
                "region": "Kuthampully, Kerala",
                "zari_type": ZariType.TESTED,
                "primary_color": "Cream",
                "secondary_color": "Multicolor Mural",
                "weight_g": 580,
                "price": 2150000,
                "mrp": 2600000,
                "sku": "RUP-KAS-003",
                "motifs": "Temple Mural Art",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            # Uppada / Venkatagiri / Mangalagiri (27-30)
            {
                "title": "Uppada Jamdani Fine Handwoven Silk Saree in Royal Magenta",
                "slug": "uppada-jamdani-fine-silk-magenta",
                "short_line": "Featherlight translucent silk embellished with non-mechanical Jamdani motifs.",
                "collection": "uppada-jamdani",
                "weave": "Uppada Jamdani",
                "region": "Uppada, Andhra Pradesh",
                "zari_type": ZariType.REAL,
                "primary_color": "Magenta",
                "secondary_color": "Pure Gold",
                "weight_g": 460,
                "price": 4650000,
                "mrp": 5400000,
                "sku": "RUP-UPP-001",
                "motifs": "Floral Jamdani Jaal & Birds",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Venkatagiri Pure Zari Silk Saree in Powder Blue & Silver",
                "slug": "venkatagiri-pure-zari-powder-blue",
                "short_line": "Historical royal court weave noted for its whisper-soft drape.",
                "collection": "uppada-jamdani",
                "weave": "Venkatagiri Handloom",
                "region": "Venkatagiri, Andhra Pradesh",
                "zari_type": ZariType.REAL,
                "primary_color": "Powder Blue",
                "secondary_color": "Silver",
                "weight_g": 490,
                "price": 2850000,
                "mrp": 3300000,
                "sku": "RUP-VEN-001",
                "motifs": "Silver Swan & Floral Buttas",
                "stock_model": StockModel.ONE_OF_ONE,
            },
            {
                "title": "Mangalagiri Pure Silk Saree with Nizam Zari Border in Mustard",
                "slug": "mangalagiri-pure-silk-nizam-border",
                "short_line": "Crisp Mangalagiri weave framed with pristine Nizam golden border.",
                "collection": "uppada-jamdani",
                "weave": "Mangalagiri Handloom",
                "region": "Mangalagiri, Andhra Pradesh",
                "zari_type": ZariType.TESTED,
                "primary_color": "Mustard Yellow",
                "secondary_color": "Forest Green",
                "weight_g": 580,
                "price": 1420000,
                "mrp": 1750000,
                "sku": "RUP-MAN-001",
                "motifs": "Nizam Border (Vanki Motifs)",
                "stock_model": StockModel.MULTI,
            },
            {
                "title": "Bridal Edit Muhurtham Kanjivaram in Temple Gold & Kumkum Red",
                "slug": "bridal-edit-kanjivaram-muhurtham-gold",
                "short_line": "The crowning wedding masterpiece with authentic silver and 24k gold zari.",
                "collection": "bridal-edit",
                "weave": "Heavy Kanjivaram Korvai",
                "region": "Kanchipuram, Tamil Nadu",
                "zari_type": ZariType.REAL,
                "primary_color": "Kumkum Red",
                "secondary_color": "24k Temple Gold",
                "weight_g": 980,
                "price": 9500000,
                "mrp": 11000000,
                "sku": "RUP-BRI-001",
                "motifs": "Gopuram, Annapakshi & Tree of Life",
                "stock_model": StockModel.ONE_OF_ONE,
            },
        ]

        created_products = []
        for s in sarees:
            prod, created = Product.objects.get_or_create(
                slug=s["slug"],
                defaults={
                    "title": s["title"],
                    "short_line": s["short_line"],
                    "description": f"Exquisite authentic handwoven {s['weave']} saree directly from artisan master weavers in {s['region']}.",
                    "story": "Crafted over 18 to 28 days on traditional wooden pit looms. Each motif carries centuries of sacred temple iconography.",
                    "fabric": "Pure Mulberry Silk",
                    "weave": s["weave"],
                    "region": s["region"],
                    "zari_type": s["zari_type"],
                    "motifs": s["motifs"],
                    "primary_color": s["primary_color"],
                    "secondary_color": s["secondary_color"],
                    "weight_g": s["weight_g"],
                    "length_m": 6.20,
                    "width_m": 1.20,
                    "blouse_included": True,
                    "blouse_length_m": 0.80,
                    "silk_mark": True,
                    "handloom_mark": True,
                    "gi_tag": True,
                    "status": ProductStatus.DRAFT,  # set live after media & variant
                    "stock_model": s["stock_model"],
                    "occasions": ["wedding", "festive", "bridal", "gifting"],
                },
            )

            # Link collection
            target_col = col_objs.get(s["collection"])
            if target_col:
                ProductCollection.objects.get_or_create(
                    product=prod, collection=target_col, defaults={"position": 1}
                )

            # Create Variant
            var, _ = Variant.objects.get_or_create(
                product=prod,
                sku=s["sku"],
                defaults={
                    "color_name": s["primary_color"],
                    "color_hex": "#5A1520" if "Maroon" in s["primary_color"] else "#B08A4E",
                    "mrp_paise": s["mrp"],
                    "price_paise": s["price"],
                    "gst_rate": 5.00,
                    "hsn_code": "5007",
                },
            )

            # Create Inventory
            inv_qty = 1 if s["stock_model"] == StockModel.ONE_OF_ONE else 5
            Inventory.objects.get_or_create(
                variant=var,
                defaults={
                    "on_hand": inv_qty,
                    "reserved": 0,
                    "reorder_level": 1,
                    "location": "Chennai Central Vault",
                },
            )

            # Create 4 media items with required alt text so publish validation passes
            media_labels = [
                "Full drape view",
                "Pallu close-up",
                "Zari border detail",
                "Daylight texture macro",
            ]
            for idx, label in enumerate(media_labels):
                Media.objects.get_or_create(
                    product=prod,
                    sort_order=idx + 1,
                    defaults={
                        "alt_text": f"{s['title']} - {label}",
                        "type": "image",
                        "is_primary": (idx == 0),
                    },
                )

            # Publish to live
            prod.status = ProductStatus.LIVE
            prod.save()
            created_products.append(prod)

        # 4b. Ready-to-Wear Kurtis & Apparel Data (Multi-Size Inventory)
        self.stdout.write("4b. Creating Ready-to-Wear Kurtis & Multi-Size Apparel...")
        kurtis_data = [
            {
                "title": "Jaipur Handblock Mul Cotton A-Line Kurti in Indigo Blue",
                "slug": "jaipur-handblock-mul-cotton-kurti",
                "short_line": "Breezy handblock printed pure mul cotton kurti for everyday grace.",
                "description": "Crafted from breathable 100% mul cotton featuring authentic Bagru handblock indigo floral prints.",
                "story": "Handblock printed by master artisans of Sanganer using natural dyes and traditional wooden blocks.",
                "fabric": "Mul Cotton",
                "fabric_category": FabricCategory.COTTON,
                "neck": NeckStyle.V_NECK,
                "sleeve": SleeveType.THREE_FOURTH,
                "kurti_length": KurtiLength.KNEE,
                "primary_color": "Indigo Blue",
                "secondary_color": "Off White",
                "occasions": ["daily_wear", "office_wear", "summer_wear"],
                "care": "Gentle hand wash in cold water with mild detergent. Dry in shade.",
                "stock_model": StockModel.MULTI,
                "price": 169900,
                "mrp": 249900,
                "sku_prefix": "RUP-KUR-JAI-BLU",
                "sizes": [("S", 34, 5), ("M", 36, 12), ("L", 38, 8), ("XL", 40, 6), ("XXL", 42, 3)],
                "size_chart": {
                    "S": {"bust": 34, "waist": 30, "hip": 38, "length": 42},
                    "M": {"bust": 36, "waist": 32, "hip": 40, "length": 42},
                    "L": {"bust": 38, "waist": 34, "hip": 42, "length": 44},
                    "XL": {"bust": 40, "waist": 36, "hip": 44, "length": 44},
                    "XXL": {"bust": 42, "waist": 38, "hip": 46, "length": 44},
                },
            },
            {
                "title": "Chanderi Silk Zari Embroidered Festive Kurti in Mustard Gold",
                "slug": "chanderi-silk-festive-mandarin-kurti",
                "short_line": "Gleaming Chanderi silk with delicate gota patti and potli buttons.",
                "description": "Lustrous Chanderi silk kurti adorned with hand-stitched gota work and delicate zari embroidery.",
                "story": "Woven on pit looms in Chanderi, Madhya Pradesh, blending fine silk warp with soft cotton weft.",
                "fabric": "Chanderi Silk",
                "fabric_category": FabricCategory.SILK,
                "neck": NeckStyle.MANDARIN,
                "sleeve": SleeveType.THREE_FOURTH,
                "kurti_length": KurtiLength.CALF,
                "primary_color": "Mustard Yellow",
                "secondary_color": "Gold",
                "occasions": ["festive_wear", "diwali", "puja", "haldi"],
                "care": "Dry clean only. Store wrapped in muslin cloth.",
                "stock_model": StockModel.MULTI,
                "price": 349900,
                "mrp": 499900,
                "sku_prefix": "RUP-KUR-CHA-YEL",
                "sizes": [("S", 34, 4), ("M", 36, 8), ("L", 38, 6), ("XL", 40, 4)],
                "size_chart": {
                    "S": {"bust": 34, "waist": 30, "hip": 38, "length": 45},
                    "M": {"bust": 36, "waist": 32, "hip": 40, "length": 45},
                    "L": {"bust": 38, "waist": 34, "hip": 42, "length": 46},
                    "XL": {"bust": 40, "waist": 36, "hip": 44, "length": 46},
                },
            },
            {
                "title": "Emerald Green Rayon Slub Everyday Straight Kurti",
                "slug": "emerald-green-rayon-slub-straight-kurti",
                "short_line": "Silky-smooth breathable rayon with minimal wooden button accents.",
                "description": "Ultra-comfortable straight cut kurti designed for long workdays and college comfort.",
                "story": "Tailored from heavy 180 GSM rayon slub fabric known for its graceful fluid drape.",
                "fabric": "Rayon Slub",
                "fabric_category": FabricCategory.RAYON,
                "neck": NeckStyle.ROUND,
                "sleeve": SleeveType.HALF,
                "kurti_length": KurtiLength.BELOW_KNEE,
                "primary_color": "Emerald Green",
                "secondary_color": "Gold",
                "occasions": ["daily_wear", "office_wear", "comfortable_wear"],
                "care": "Machine wash cold gentle cycle. Do not wring.",
                "stock_model": StockModel.MULTI,
                "price": 129900,
                "mrp": 199900,
                "sku_prefix": "RUP-KUR-RAY-GRN",
                "sizes": [("XS", 32, 3), ("S", 34, 6), ("M", 36, 10), ("L", 38, 8), ("XL", 40, 4)],
                "size_chart": {
                    "XS": {"bust": 32, "waist": 28, "hip": 36, "length": 43},
                    "S": {"bust": 34, "waist": 30, "hip": 38, "length": 43},
                    "M": {"bust": 36, "waist": 32, "hip": 40, "length": 43},
                    "L": {"bust": 38, "waist": 34, "hip": 42, "length": 44},
                    "XL": {"bust": 40, "waist": 36, "hip": 44, "length": 44},
                },
            },
            {
                "title": "Crimson Red Pure Georgette Flared Anarkali Kurti",
                "slug": "crimson-red-georgette-anarkali-kurti",
                "short_line": "Stately floor-skimming volume with shimmering sequin yoke border.",
                "description": "Lavish 32-kali anarkali kurti crafted from sheer pure georgette lined with soft santoon.",
                "story": "Handcrafted with flared kalis providing exceptional circular movement for evening soirees.",
                "fabric": "Pure Georgette",
                "fabric_category": FabricCategory.GEORGETTE,
                "neck": NeckStyle.SWEETHEART,
                "sleeve": SleeveType.BELL,
                "kurti_length": KurtiLength.ANKLE,
                "primary_color": "Crimson Red",
                "secondary_color": "Gold",
                "occasions": ["wedding_guest", "reception", "party_wear"],
                "care": "Dry clean only.",
                "stock_model": StockModel.MULTI,
                "price": 420000,
                "mrp": 550000,
                "sku_prefix": "RUP-KUR-GEO-RED",
                "sizes": [("S", 34, 3), ("M", 36, 7), ("L", 38, 5), ("XL", 40, 3), ("XXL", 42, 2)],
                "size_chart": {
                    "S": {"bust": 34, "waist": 30, "hip": 40, "length": 50},
                    "M": {"bust": 36, "waist": 32, "hip": 42, "length": 50},
                    "L": {"bust": 38, "waist": 34, "hip": 44, "length": 52},
                    "XL": {"bust": 40, "waist": 36, "hip": 46, "length": 52},
                    "XXL": {"bust": 42, "waist": 38, "hip": 48, "length": 52},
                },
            },
            {
                "title": "Kalamkari Handblock Pure Cotton Formal Work Kurti",
                "slug": "kalamkari-artisan-pure-cotton-kurti",
                "short_line": "Earthy pen-kalam motifs on crisp Andhra unbleached cotton.",
                "description": "Tailored office-ready kurti inspired by ancient temple narrative scroll art of Srikalahasti.",
                "story": "Crafted with vegetable dyes using the traditional 17-step natural washing and mordant method.",
                "fabric": "Handloom Cotton",
                "fabric_category": FabricCategory.COTTON,
                "neck": NeckStyle.NOTCH,
                "sleeve": SleeveType.FULL,
                "kurti_length": KurtiLength.KNEE,
                "primary_color": "Earthy Rust",
                "secondary_color": "Black",
                "occasions": ["office_wear", "business_wear", "formal_wear"],
                "care": "Gentle hand wash in cold water.",
                "stock_model": StockModel.MULTI,
                "price": 185000,
                "mrp": 260000,
                "sku_prefix": "RUP-KUR-KAL-RST",
                "sizes": [("S", 34, 5), ("M", 36, 8), ("L", 38, 6), ("XL", 40, 4)],
                "size_chart": {
                    "S": {"bust": 34, "waist": 30, "hip": 38, "length": 42},
                    "M": {"bust": 36, "waist": 32, "hip": 40, "length": 42},
                    "L": {"bust": 38, "waist": 34, "hip": 42, "length": 44},
                    "XL": {"bust": 40, "waist": 36, "hip": 44, "length": 44},
                },
            },
        ]

        kurti_collection = col_objs.get("everyday-kurtis")
        for k in kurtis_data:
            k_prod, _ = Product.objects.get_or_create(
                slug=k["slug"],
                defaults={
                    "title": k["title"],
                    "product_type": ProductType.KURTI,
                    "short_line": k["short_line"],
                    "description": k["description"],
                    "story": k["story"],
                    "fabric": k["fabric"],
                    "fabric_category": k["fabric_category"],
                    "neck": k["neck"],
                    "sleeve": k["sleeve"],
                    "kurti_length": k["kurti_length"],
                    "primary_color": k["primary_color"],
                    "secondary_color": k["secondary_color"],
                    "occasions": k["occasions"],
                    "care": k["care"],
                    "status": ProductStatus.DRAFT,
                    "stock_model": k["stock_model"],
                    "size_chart": k["size_chart"],
                },
            )

            if kurti_collection:
                ProductCollection.objects.get_or_create(
                    product=k_prod, collection=kurti_collection, defaults={"position": 1}
                )

            # Create variants per size
            for size_code, chest, stock_qty in k["sizes"]:
                sku = f"{k['sku_prefix']}-{size_code}"
                k_var, _ = Variant.objects.get_or_create(
                    sku=sku,
                    defaults={
                        "product": k_prod,
                        "color_name": k["primary_color"],
                        "color_hex": "#1A365D",
                        "size": size_code,
                        "chest_inches": chest,
                        "mrp_paise": k["mrp"],
                        "price_paise": k["price"],
                        "hsn_code": "6204",
                        "gst_rate": 12.00 if k["price"] > 100000 else 5.00,
                    },
                )
                Inventory.objects.get_or_create(
                    variant=k_var,
                    defaults={
                        "on_hand": stock_qty,
                        "reserved": 0,
                        "reorder_level": 2,
                        "location": "Chennai Ready Vault",
                    },
                )

            # 4 Media items for publish validation
            k_media_labels = [
                "Front portrait drape",
                "Neckline and yoke detail",
                "Sleeve cuff embroidery",
                "Fabric texture zoom",
            ]
            for idx, label in enumerate(k_media_labels):
                Media.objects.get_or_create(
                    product=k_prod,
                    sort_order=idx + 1,
                    defaults={
                        "alt_text": f"{k['title']} - {label}",
                        "type": "image",
                        "is_primary": (idx == 0),
                    },
                )

            k_prod.status = ProductStatus.LIVE
            k_prod.save()
            created_products.append(k_prod)

        # 5. Coupons
        self.stdout.write("5. Creating standard promotional coupons...")
        Coupon.objects.get_or_create(
            code="RUPAARI10",
            defaults={
                "type": CouponType.PERCENT,
                "value": 10,
                "min_cart_paise": 500000,
                "max_discount_paise": 200000,
                "starts_at": timezone.now() - timedelta(days=1),
                "ends_at": timezone.now() + timedelta(days=365),
                "usage_limit": 5000,
                "per_user_limit": 1,
                "is_active": True,
            },
        )
        Coupon.objects.get_or_create(
            code="HERITAGE2500",
            defaults={
                "type": CouponType.FLAT,
                "value": 250000,
                "min_cart_paise": 2500000,
                "starts_at": timezone.now() - timedelta(days=1),
                "ends_at": timezone.now() + timedelta(days=365),
                "usage_limit": 1000,
                "per_user_limit": 1,
                "is_active": True,
            },
        )
        Coupon.objects.get_or_create(
            code="FREESHIP",
            defaults={
                "type": CouponType.FREE_SHIPPING,
                "value": 0,
                "min_cart_paise": 0,
                "starts_at": timezone.now() - timedelta(days=1),
                "ends_at": timezone.now() + timedelta(days=365),
                "usage_limit": 10000,
                "per_user_limit": 2,
                "is_active": True,
            },
        )

        # 6. Sample Customer & Address & Sample Orders in each status
        self.stdout.write("6. Creating sample customer and lifecycle orders...")
        sample_customer, _ = User.objects.get_or_create(
            phone="+919876543210",
            defaults={
                "email": "priya.nair@example.com",
                "full_name": "Priya Nair",
                "phone_verified": True,
                "marketing_consent": True,
                "consent_at": timezone.now(),
            },
        )
        sample_addr, _ = Address.objects.get_or_create(
            user=sample_customer,
            name="Priya Nair",
            phone="+919876543210",
            defaults={
                "line1": "Flat 4B, Temple Towers, Poes Garden",
                "city": "Chennai",
                "state": "Tamil Nadu",
                "pincode": "600086",
                "country": "India",
                "is_default": True,
            },
        )

        # Sample Order in CONFIRMED status
        ord1, _ = Order.objects.get_or_create(
            order_no="RUP-2027-000001",
            defaults={
                "user": sample_customer,
                "status": OrderStatus.CONFIRMED,
                "payment_status": PaymentStatus.CAPTURED,
                "fulfilment_status": FulfilmentStatus.UNFULFILLED,
                "subtotal": 3850000,
                "discount": 0,
                "shipping": 0,
                "tax": 183333,
                "total": 3850000,
                "shipping_address": {
                    "name": sample_addr.name,
                    "phone": sample_addr.phone,
                    "city": sample_addr.city,
                    "state": sample_addr.state,
                    "pincode": sample_addr.pincode,
                },
                "placed_at": timezone.now() - timedelta(hours=3),
            },
        )
        generate_invoice_for_order(ord1)

        # Sample Order in SHIPPED status
        ord2, _ = Order.objects.get_or_create(
            order_no="RUP-2027-000002",
            defaults={
                "user": sample_customer,
                "status": OrderStatus.SHIPPED,
                "payment_status": PaymentStatus.CAPTURED,
                "fulfilment_status": FulfilmentStatus.SHIPPED,
                "subtotal": 1850000,
                "discount": 0,
                "shipping": 0,
                "tax": 88095,
                "total": 1850000,
                "shipping_address": {
                    "name": sample_addr.name,
                    "phone": sample_addr.phone,
                    "city": sample_addr.city,
                    "state": sample_addr.state,
                    "pincode": sample_addr.pincode,
                },
                "placed_at": timezone.now() - timedelta(days=2),
            },
        )
        generate_invoice_for_order(ord2)

        # Sample Order in DELIVERED status
        ord3, _ = Order.objects.get_or_create(
            order_no="RUP-2027-000003",
            defaults={
                "user": sample_customer,
                "status": OrderStatus.DELIVERED,
                "payment_status": PaymentStatus.CAPTURED,
                "fulfilment_status": FulfilmentStatus.DELIVERED,
                "subtotal": 4200000,
                "discount": 200000,
                "shipping": 0,
                "tax": 190476,
                "total": 4000000,
                "shipping_address": {
                    "name": sample_addr.name,
                    "phone": sample_addr.phone,
                    "city": sample_addr.city,
                    "state": sample_addr.state,
                    "pincode": sample_addr.pincode,
                },
                "placed_at": timezone.now() - timedelta(days=4),
            },
        )
        generate_invoice_for_order(ord3)

        # 7. Wagtail CMS Editorial Pages
        self.stdout.write("7. Seeding Wagtail CMS editorial pages and journal...")
        from wagtail.models import Page, Site

        from apps.content.models import (
            CraftPage,
            HomePage,
            JournalIndexPage,
            JournalPostPage,
            PolicyPage,
            StoryPage,
        )

        root = Page.get_first_root_node()
        home = HomePage.objects.first()
        if not home:
            # Delete default welcome page if present
            default_welcome = Page.objects.filter(slug="home").first()
            if default_welcome:
                default_welcome.delete()

            home = HomePage(
                title="RUPAARI Flagship",
                slug="home",
                hero_headline="Rediscover Yourself.",
                hero_tagline="Handcrafted South Indian Silk Sarees",
                hero_cta_text="Explore Collections",
                hero_cta_link="/collections/kanjivaram-heritage",
                brand_story_snippet="Same roots. New dreams. Tradition is the foundation, not the limit.",
            )
            root.add_child(instance=home)
            home.save_revision().publish()

            site = Site.objects.filter(is_default_site=True).first()
            if site:
                site.root_page = home
                site.save()
            else:
                Site.objects.create(
                    hostname="localhost", port=8000, root_page=home, is_default_site=True
                )

        if not StoryPage.objects.filter(slug="our-story").exists():
            story = StoryPage(
                title="Our Story",
                slug="our-story",
                subtitle="Where Heritage Meets the Modern Woman",
                body="<p>RUPAARI was born from a deep reverence for the sacred looms of Tamil Nadu, Karnataka, Andhra Pradesh, and Kerala. We bridge centuries of master craftsmanship with contemporary silhouettes.</p>",
            )
            home.add_child(instance=story)
            story.save_revision().publish()

        if not CraftPage.objects.filter(slug="our-craft").exists():
            craft = CraftPage(
                title="Our Craft",
                slug="our-craft",
                subtitle="The Sacred Geometry of Pure Zari & Korvai Weaving",
                body="<p>Every RUPAARI saree takes between 14 to 30 days of meticulous pit-loom weaving. Korvai weaving joins contrasting borders and body with interlocking wefts so durable they outlive generations.</p>",
            )
            home.add_child(instance=craft)
            craft.save_revision().publish()

        if not PolicyPage.objects.filter(slug="shipping-returns").exists():
            policy = PolicyPage(
                title="Shipping & Returns Policy",
                slug="shipping-returns",
                body="<p>Complimentary insured domestic shipping on all orders over ₹5,000. 7-day hassle-free returns with optional Store Credit (+5% bonus value).</p>",
            )
            home.add_child(instance=policy)
            policy.save_revision().publish()

        journal_index = JournalIndexPage.objects.first()
        if not journal_index:
            journal_index = JournalIndexPage(
                title="Stories Beyond the Saree",
                slug="journal",
                intro="Essays on handloom provenance, temple iconography, and bridal heirlooms.",
            )
            home.add_child(instance=journal_index)
            journal_index.save_revision().publish()

        if not JournalPostPage.objects.filter(slug="anatomy-of-kanjivaram-korvai").exists():
            post = JournalPostPage(
                title="The Anatomy of Kanjivaram Korvai",
                slug="anatomy-of-kanjivaram-korvai",
                author_name="Meenakshi S., Textile Historian",
                reading_time_minutes=6,
                excerpt="Why the interlocking temple border of Kanchipuram requires two master weavers on a single loom.",
                body="<p>In the temple town of Kanchipuram, weaving is not merely trade—it is devotion. Korvai, meaning 'to link together' in Tamil, is the rarest technique where the warp of the body and border are woven separately and locked together with petni jointure.</p>",
            )
            journal_index.add_child(instance=post)
            post.save_revision().publish()

        saree_count = Product.objects.filter(product_type=ProductType.SAREE).count()
        kurti_count = Product.objects.filter(product_type=ProductType.KURTI).count()
        self.stdout.write(self.style.SUCCESS("Successfully seeded RUPAARI backend database!"))
        self.stdout.write(
            self.style.SUCCESS(
                f"Catalog: {saree_count} Silk Sarees & {kurti_count} Ready-to-Wear Kurtis across 8 collections."
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Staff credentials created for all 7 roles (Password: Rupaari@2026!)"
            )
        )
