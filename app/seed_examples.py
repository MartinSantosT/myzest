"""
Zest — Example Data Seeder (Bilingual EN/ES)
Seeds 4 representative recipes, 2 memories, 1 cookbook with bundled photos.
Called on first user registration or by demo-server seed script.

The 4 examples are curated to model good organization (categories + tags):
  1. Grandma's Sunday Pasta — emotional family main dish
  2. Morning Banana Pancakes — quick (<30 min), kid-friendly
  3. Chocolate Lava Cake — dessert
  4. Homemade Guacamole — quick Mexican appetizer (variety)
(S72-M, decisión Martin: bajar de 12 → 4. Nota: no hay foto de bebida en el
seed actual, por eso la 4ta es una botana mexicana en vez de una bebida.)

Photos are bundled in app/static/seed/ and copied to app/static/uploads/ on seed.
All data is tagged with "Example"/"Ejemplo" tag and is_example=True for easy cleanup.

The `lang` parameter determines which language the seed data is created in.
"""

import os
import shutil
from datetime import date
from sqlalchemy import insert
from slugify import slugify

from . import models
from .models import (
    User, Recipe, Ingredient, Step, Category, Tag,
    recipe_categories, recipe_tags, Memory, MemoryPhoto,
    Cookbook, cookbook_recipes, RecipeImage
)


# === PATHS ===
SEED_DIR = os.path.join(os.path.dirname(__file__), "static", "seed")
UPLOADS_DIR = os.path.join(os.path.dirname(__file__), "static", "uploads")


def parse_qty(s):
    """Convert quantity string to float. Handles fractions like '1/4', '1/2'."""
    if not s or not s.strip():
        return None
    s = s.strip()
    if '/' in s:
        parts = s.split('/')
        return float(parts[0]) / float(parts[1])
    try:
        return float(s)
    except ValueError:
        return None


def copy_seed_photo(filename):
    """Copy a photo from seed/ to uploads/. Returns the URL for DB storage."""
    src = os.path.join(SEED_DIR, filename)
    dst = os.path.join(UPLOADS_DIR, filename)
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        return f"/static/uploads/{filename}"
    return None


# ============================================================
# BILINGUAL DATA DEFINITIONS
# ============================================================

SEED_CATEGORIES = {
    "en": [
        "Breakfast", "Lunch", "Dinner", "Desserts", "Appetizers",
        "Soups", "Salads", "Pasta", "Seafood", "Vegetarian",
        "Mexican", "Italian", "Asian", "Baking", "Quick Meals"
    ],
    "es": [
        "Desayuno", "Comida", "Cena", "Postres", "Entradas",
        "Sopas", "Ensaladas", "Pastas", "Mariscos", "Vegetariano",
        "Mexicana", "Italiana", "Asiática", "Repostería", "Comida Rápida"
    ],
}

SEED_TAGS = {
    "en": [
        ("Family Favorite", "#f97316"),
        ("Quick & Easy", "#22c55e"),
        ("Weekend Special", "#8b5cf6"),
        ("Comfort Food", "#ef4444"),
        ("Healthy", "#06b6d4"),
        ("Party", "#ec4899"),
        ("Holiday", "#eab308"),
        ("Kid Friendly", "#3b82f6"),
    ],
    "es": [
        ("Favorito Familiar", "#f97316"),
        ("Rápido y Fácil", "#22c55e"),
        ("Especial de Fin de Semana", "#8b5cf6"),
        ("Comida Reconfortante", "#ef4444"),
        ("Saludable", "#06b6d4"),
        ("Para Fiestas", "#ec4899"),
        ("Festivo", "#eab308"),
        ("Para Niños", "#3b82f6"),
    ],
}

EXAMPLE_TAG = {
    "en": ("Example", "#a78bfa"),
    "es": ("Ejemplo", "#a78bfa"),
}

# --- Category name mapping (EN key → index) for recipe assignments ---
# Recipes reference categories by index position
_CAT_MAP = {
    "Breakfast": 0, "Lunch": 1, "Dinner": 2, "Desserts": 3, "Appetizers": 4,
    "Soups": 5, "Salads": 6, "Pasta": 7, "Seafood": 8, "Vegetarian": 9,
    "Mexican": 10, "Italian": 11, "Asian": 12, "Baking": 13, "Quick Meals": 14,
}

# --- Tag name mapping (EN key → index) for recipe assignments ---
_TAG_MAP = {
    "Family Favorite": 0, "Quick & Easy": 1, "Weekend Special": 2,
    "Comfort Food": 3, "Healthy": 4, "Party": 5, "Holiday": 6, "Kid Friendly": 7,
}


# NOTE: the 4 recipes below are intentionally curated (1 emotional main,
# 1 quick, 1 dessert, 1 Mexican appetizer). Memories reference recipes by
# position, so recipe order here must stay in sync with SEED_MEMORIES /
# SEED_COOKBOOK indices below.
SEED_RECIPES = {
    "en": [
        {
            "title": "Grandma's Sunday Pasta",
            "description": "The recipe that started it all. Every Sunday, grandma would fill the house with the aroma of slow-cooked tomato sauce. This is that recipe, exactly as she made it.",
            "prep_time": 20, "cook_time": 120, "servings": 6, "rating": 5,
            "is_favorite": True,
            "photo": "seed_recipe_pasta.jpg",
            "cat_indices": [2, 11, 7],  # Dinner, Italian, Pasta
            "tag_indices": [0, 3, 2],   # Family Favorite, Comfort Food, Weekend Special
            "ingredients": [
                ("2", "lbs", "San Marzano tomatoes", "canned, crushed"),
                ("1", "lb", "spaghetti", ""),
                ("4", "cloves", "garlic", "minced"),
                ("1", "large", "onion", "diced"),
                ("1/4", "cup", "olive oil", "extra virgin"),
                ("1", "bunch", "fresh basil", ""),
                ("1", "tsp", "sugar", "to balance acidity"),
                ("", "", "salt and pepper", "to taste"),
                ("1", "cup", "Parmigiano-Reggiano", "freshly grated"),
            ],
            "steps": [
                "Heat olive oil in a large heavy-bottomed pot over medium heat. Add diced onion and cook until translucent, about 5 minutes.",
                "Add minced garlic and cook for 1 minute until fragrant. Don't let it burn.",
                "Pour in the crushed San Marzano tomatoes. Add sugar, salt, and pepper. Stir well.",
                "Bring to a gentle simmer, then reduce heat to low. Cover partially and let it cook for 2 hours, stirring occasionally. This slow cooking is the secret — don't rush it.",
                "In the last 15 minutes, cook spaghetti in salted boiling water until al dente. Reserve 1 cup of pasta water before draining.",
                "Tear fresh basil leaves and add to the sauce. Toss pasta with sauce, adding pasta water as needed for silkiness.",
                "Serve with freshly grated Parmigiano-Reggiano. Close your eyes. You're at grandma's table again."
            ]
        },
        {
            "title": "Morning Banana Pancakes",
            "description": "Fluffy pancakes that became our Saturday morning tradition. The kids wake up to the smell and come running downstairs still in pajamas.",
            "prep_time": 10, "cook_time": 15, "servings": 4, "rating": 5,
            "is_favorite": True,
            "photo": "seed_recipe_pancakes.jpg",
            "cat_indices": [0],       # Breakfast
            "tag_indices": [0, 1, 7], # Family Favorite, Quick & Easy, Kid Friendly
            "ingredients": [
                ("2", "cups", "all-purpose flour", ""),
                ("2", "large", "ripe bananas", "mashed"),
                ("2", "", "eggs", ""),
                ("1", "cup", "milk", ""),
                ("2", "tbsp", "butter", "melted"),
                ("2", "tbsp", "maple syrup", "plus more for serving"),
                ("2", "tsp", "baking powder", ""),
                ("1", "pinch", "cinnamon", ""),
                ("1", "pinch", "salt", ""),
            ],
            "steps": [
                "In a large bowl, mash the bananas until smooth. Add eggs, milk, melted butter, and maple syrup. Whisk together.",
                "In a separate bowl, combine flour, baking powder, cinnamon, and salt.",
                "Pour wet ingredients into dry ingredients. Stir until just combined — lumps are okay! Overmixing makes tough pancakes.",
                "Heat a non-stick pan or griddle over medium heat. Lightly butter the surface.",
                "Pour 1/4 cup batter per pancake. Cook until bubbles form on the surface, about 2 minutes. Flip and cook 1 more minute.",
                "Serve stacked with fresh banana slices and a generous drizzle of maple syrup."
            ]
        },
        {
            "title": "Chocolate Lava Cake",
            "description": "The dessert that never fails to impress. Break the crust with a spoon and watch the warm chocolate flow out. Pure drama on a plate.",
            "prep_time": 15, "cook_time": 14, "servings": 4, "rating": 5,
            "is_favorite": True,
            "photo": "seed_recipe_lava_cake.jpg",
            "cat_indices": [3, 13],  # Desserts, Baking
            "tag_indices": [2, 5],   # Weekend Special, Party
            "ingredients": [
                ("6", "oz", "dark chocolate", "70% cacao, chopped"),
                ("1/2", "cup", "unsalted butter", ""),
                ("2", "", "whole eggs", ""),
                ("2", "", "egg yolks", ""),
                ("1/4", "cup", "sugar", ""),
                ("2", "tbsp", "all-purpose flour", ""),
                ("1", "pinch", "salt", ""),
                ("", "", "powdered sugar", "for dusting"),
                ("", "", "vanilla ice cream", "for serving"),
            ],
            "steps": [
                "Preheat oven to 425°F (220°C). Butter and flour 4 ramekins generously.",
                "Melt chocolate and butter together in a double boiler or microwave (30-second intervals). Stir until smooth.",
                "In a separate bowl, whisk eggs, egg yolks, and sugar until thick and pale, about 2 minutes.",
                "Fold the chocolate mixture into the egg mixture. Gently fold in flour and salt.",
                "Divide batter among prepared ramekins. You can refrigerate them up to 8 hours before baking — perfect for dinner parties.",
                "Bake for exactly 12-14 minutes. The edges should be firm but the center should jiggle slightly.",
                "Let cool for 1 minute, then invert onto plates. Tap gently and lift ramekin. Dust with powdered sugar.",
                "Serve immediately with vanilla ice cream. The contrast of warm chocolate and cold ice cream is everything."
            ]
        },
        {
            "title": "Homemade Guacamole",
            "description": "The recipe we make every game day, every party, every 'we need a snack' moment. Simple, fresh, and always gone in minutes.",
            "prep_time": 10, "cook_time": 0, "servings": 4, "rating": 5,
            "is_favorite": True,
            "photo": "seed_recipe_guacamole.jpg",
            "cat_indices": [4, 10],     # Appetizers, Mexican
            "tag_indices": [1, 5, 7],   # Quick & Easy, Party, Kid Friendly
            "ingredients": [
                ("3", "large", "ripe avocados", ""),
                ("1", "", "lime", "juiced"),
                ("1/2", "", "red onion", "finely diced"),
                ("1", "", "jalapeño", "seeded and minced"),
                ("1/4", "cup", "fresh cilantro", "chopped"),
                ("1", "", "Roma tomato", "diced, seeds removed"),
                ("1/2", "tsp", "salt", ""),
                ("1", "pinch", "cumin", ""),
            ],
            "steps": [
                "Cut avocados in half, remove pits, and scoop flesh into a bowl.",
                "Add lime juice immediately (prevents browning) and mash with a fork to desired consistency. We like it chunky.",
                "Fold in diced red onion, minced jalapeño, cilantro, and tomato.",
                "Season with salt and a pinch of cumin. Taste and adjust — it should be bright and slightly tangy.",
                "Serve immediately with warm tortilla chips. Pro tip: press plastic wrap directly onto the surface to store leftovers (but there won't be any)."
            ]
        },
    ],
    "es": [
        {
            "title": "Pasta Dominical de la Abuela",
            "description": "La receta que empezó todo. Cada domingo, la abuela llenaba la casa con el aroma de salsa de tomate cocida lentamente. Esta es esa receta, exactamente como ella la hacía.",
            "prep_time": 20, "cook_time": 120, "servings": 6, "rating": 5,
            "is_favorite": True,
            "photo": "seed_recipe_pasta.jpg",
            "cat_indices": [2, 11, 7],
            "tag_indices": [0, 3, 2],
            "ingredients": [
                ("2", "lbs", "tomates San Marzano", "enlatados, triturados"),
                ("1", "lb", "espagueti", ""),
                ("4", "dientes", "ajo", "picado finamente"),
                ("1", "grande", "cebolla", "picada en cubos"),
                ("1/4", "taza", "aceite de oliva", "extra virgen"),
                ("1", "manojo", "albahaca fresca", ""),
                ("1", "cdta", "azúcar", "para equilibrar la acidez"),
                ("", "", "sal y pimienta", "al gusto"),
                ("1", "taza", "Parmigiano-Reggiano", "recién rallado"),
            ],
            "steps": [
                "Calienta el aceite de oliva en una olla grande de fondo grueso a fuego medio. Agrega la cebolla picada y cocina hasta que esté transparente, unos 5 minutos.",
                "Agrega el ajo picado y cocina 1 minuto hasta que suelte su aroma. No dejes que se queme.",
                "Vierte los tomates San Marzano triturados. Agrega azúcar, sal y pimienta. Mezcla bien.",
                "Lleva a un hervor suave, luego baja el fuego. Tapa parcialmente y deja cocinar 2 horas, revolviendo de vez en cuando. La cocción lenta es el secreto — no la apresures.",
                "En los últimos 15 minutos, cocina el espagueti en agua hirviendo con sal hasta que esté al dente. Reserva 1 taza del agua de la pasta antes de colar.",
                "Rompe hojas de albahaca fresca y agrégalas a la salsa. Mezcla la pasta con la salsa, agregando agua de pasta según sea necesario.",
                "Sirve con Parmigiano-Reggiano recién rallado. Cierra los ojos. Estás en la mesa de la abuela otra vez."
            ]
        },
        {
            "title": "Hot Cakes de Plátano",
            "description": "Hot cakes esponjosos que se volvieron nuestra tradición de los sábados. Los niños se despiertan con el olor y bajan corriendo en pijama.",
            "prep_time": 10, "cook_time": 15, "servings": 4, "rating": 5,
            "is_favorite": True,
            "photo": "seed_recipe_pancakes.jpg",
            "cat_indices": [0],
            "tag_indices": [0, 1, 7],
            "ingredients": [
                ("2", "tazas", "harina para todo uso", ""),
                ("2", "grandes", "plátanos maduros", "machacados"),
                ("2", "", "huevos", ""),
                ("1", "taza", "leche", ""),
                ("2", "cdas", "mantequilla", "derretida"),
                ("2", "cdas", "miel de maple", "y más para servir"),
                ("2", "cdtas", "polvo para hornear", ""),
                ("1", "pizca", "canela", ""),
                ("1", "pizca", "sal", ""),
            ],
            "steps": [
                "En un tazón grande, machaca los plátanos hasta que estén suaves. Agrega huevos, leche, mantequilla derretida y miel de maple. Bate todo junto.",
                "En otro tazón, combina harina, polvo para hornear, canela y sal.",
                "Vierte los ingredientes húmedos sobre los secos. Revuelve hasta apenas mezclar — los grumos están bien. Si mezclas de más quedan duros.",
                "Calienta un sartén antiadherente a fuego medio. Engrasa ligeramente con mantequilla.",
                "Vierte 1/4 de taza de mezcla por hot cake. Cocina hasta que se formen burbujas en la superficie, unos 2 minutos. Voltea y cocina 1 minuto más.",
                "Sirve apilados con rebanadas de plátano fresco y un generoso chorrito de miel de maple."
            ]
        },
        {
            "title": "Volcán de Chocolate",
            "description": "El postre que nunca falla en impresionar. Rompe la costra con una cuchara y mira cómo fluye el chocolate caliente. Puro drama en un plato.",
            "prep_time": 15, "cook_time": 14, "servings": 4, "rating": 5,
            "is_favorite": True,
            "photo": "seed_recipe_lava_cake.jpg",
            "cat_indices": [3, 13],
            "tag_indices": [2, 5],
            "ingredients": [
                ("170", "g", "chocolate oscuro", "70% cacao, picado"),
                ("1/2", "taza", "mantequilla sin sal", ""),
                ("2", "", "huevos enteros", ""),
                ("2", "", "yemas de huevo", ""),
                ("1/4", "taza", "azúcar", ""),
                ("2", "cdas", "harina para todo uso", ""),
                ("1", "pizca", "sal", ""),
                ("", "", "azúcar glass", "para decorar"),
                ("", "", "helado de vainilla", "para acompañar"),
            ],
            "steps": [
                "Precalienta el horno a 220°C. Engrasa y enharina 4 ramequines generosamente.",
                "Derrite el chocolate y la mantequilla juntos a baño maría o en microondas (intervalos de 30 segundos). Mezcla hasta que quede suave.",
                "En otro tazón, bate los huevos, las yemas y el azúcar hasta que espesen y queden pálidos, unos 2 minutos.",
                "Incorpora la mezcla de chocolate a la mezcla de huevo. Agrega suavemente la harina y la sal.",
                "Divide la mezcla en los ramequines preparados. Puedes refrigerarlos hasta 8 horas antes de hornear — perfecto para cenas.",
                "Hornea exactamente 12-14 minutos. Los bordes deben estar firmes pero el centro debe temblar ligeramente.",
                "Deja enfriar 1 minuto, luego voltea sobre platos. Golpea suavemente y levanta el ramequín. Espolvorea con azúcar glass.",
                "Sirve inmediatamente con helado de vainilla. El contraste del chocolate caliente y el helado frío lo es todo."
            ]
        },
        {
            "title": "Guacamole Casero",
            "description": "La receta que hacemos cada día de partido, cada fiesta, cada momento de 'necesitamos un snack'. Simple, fresco y siempre se acaba en minutos.",
            "prep_time": 10, "cook_time": 0, "servings": 4, "rating": 5,
            "is_favorite": True,
            "photo": "seed_recipe_guacamole.jpg",
            "cat_indices": [4, 10],
            "tag_indices": [1, 5, 7],
            "ingredients": [
                ("3", "grandes", "aguacates maduros", ""),
                ("1", "", "limón", "su jugo"),
                ("1/2", "", "cebolla morada", "picada finamente"),
                ("1", "", "chile serrano", "sin semillas, picado finamente"),
                ("1/4", "taza", "cilantro fresco", "picado"),
                ("1", "", "jitomate Roma", "picado, sin semillas"),
                ("1/2", "cdta", "sal", ""),
                ("1", "pizca", "comino", ""),
            ],
            "steps": [
                "Corta los aguacates por la mitad, quita el hueso y saca la pulpa con una cuchara.",
                "Agrega jugo de limón inmediatamente (evita que se oxide) y machaca con un tenedor a la consistencia deseada. Nos gusta con trozos.",
                "Incorpora cebolla morada picada, chile serrano, cilantro y jitomate.",
                "Sazona con sal y una pizca de comino. Prueba y ajusta — debe ser fresco y ligeramente ácido.",
                "Sirve inmediatamente con totopos calientes. Tip: presiona papel film directamente sobre la superficie para guardar sobrantes (pero no va a haber)."
            ]
        },
    ],
}


SEED_MEMORIES = {
    "en": [
        {
            "title": "The Sunday That Started It All",
            "description": "It was raining outside when I decided to try grandma's pasta recipe from that old notebook she left me. The sauce simmered for two hours while I read her handwritten notes in the margins. 'Don't rush the tomatoes,' she wrote. I didn't. And for those two hours, she was right there in the kitchen with me.",
            "event_date": date(2025, 3, 15),
            "location": "Home Kitchen, Portland",
            "recipe_index": 0,
            "photos": [
                ("seed_memory_pasta_1.jpg", "Cooking together, just like she taught us"),
                ("seed_memory_pasta_2.jpg", "Hands that know the recipe by heart"),
            ],
        },
        {
            "title": "Pancake Saturday Tradition",
            "description": "Every Saturday morning for the past year, the kids wake up to banana pancakes. They know the routine now — Emma mashes the bananas, Lucas cracks the eggs (mostly successfully). It's not just breakfast. It's our thing. Years from now, when they're grown up, I hope they remember the smell of these pancakes on Saturday mornings.",
            "event_date": date(2025, 11, 8),
            "location": "Home Kitchen, Portland",
            "recipe_index": 1,
            "photos": [
                ("seed_memory_pancakes_1.jpg", "Saturday mornings are for pancakes"),
                ("seed_memory_pancakes_2.jpg", "The table is set, come and get it"),
            ],
        },
    ],
    "es": [
        {
            "title": "El Domingo Que Empezó Todo",
            "description": "Estaba lloviendo afuera cuando decidí probar la receta de pasta de la abuela de aquel viejo cuaderno que me dejó. La salsa hirvió a fuego lento por dos horas mientras yo leía sus notas escritas a mano en los márgenes. 'No apresures los jitomates,' escribió. No lo hice. Y durante esas dos horas, ella estuvo ahí conmigo en la cocina.",
            "event_date": date(2025, 3, 15),
            "location": "Cocina de Casa, Portland",
            "recipe_index": 0,
            "photos": [
                ("seed_memory_pasta_1.jpg", "Cocinando juntos, como ella nos enseñó"),
                ("seed_memory_pasta_2.jpg", "Manos que conocen la receta de memoria"),
            ],
        },
        {
            "title": "La Tradición de Hot Cakes del Sábado",
            "description": "Cada sábado por la mañana durante el último año, los niños se despiertan con hot cakes de plátano. Ya conocen la rutina — Emma machaca los plátanos, Lucas rompe los huevos (casi siempre bien). No es solo desayuno. Es lo nuestro. Dentro de muchos años, cuando sean grandes, espero que recuerden el olor de estos hot cakes los sábados por la mañana.",
            "event_date": date(2025, 11, 8),
            "location": "Cocina de Casa, Portland",
            "recipe_index": 1,
            "photos": [
                ("seed_memory_pancakes_1.jpg", "Los sábados por la mañana son para hot cakes"),
                ("seed_memory_pancakes_2.jpg", "La mesa está puesta, vengan a comer"),
            ],
        },
    ],
}


SEED_COOKBOOK = {
    "en": {
        "name": "Family Favorites",
        "description": "The recipes that define us. Every dish here comes with a story, a memory, and a reason to cook it again.",
        "note": "Started this collection in 2025 when I realized our best family moments always happened around food. These aren't just recipes — they're the soundtrack of our kitchen.",
    },
    "es": {
        "name": "Favoritos de la Familia",
        "description": "Las recetas que nos definen. Cada platillo aquí viene con una historia, un recuerdo y una razón para volver a cocinarlo.",
        "note": "Empecé esta colección en 2025 cuando me di cuenta de que nuestros mejores momentos en familia siempre sucedían alrededor de la comida. No son solo recetas — son la banda sonora de nuestra cocina.",
    },
    "cover_1": "seed_cookbook_cover_1.jpg",
    "cover_2": "seed_cookbook_cover_2.jpg",
    "recipe_indices": [0, 1, 2, 3],
}


# ============================================================
# MAIN SEED FUNCTION
# ============================================================

def seed_user_examples(db, user_id, lang="en"):
    """
    Seed example data for a user in the specified language.
    Called on first registration or by demo-server seed script.

    Args:
        db: SQLAlchemy session
        user_id: ID of the user to seed data for
        lang: Language for seed data ("en" or "es"). Defaults to "en".
    """
    if lang not in ("en", "es"):
        lang = "en"

    cat_names = SEED_CATEGORIES[lang]
    tag_list = SEED_TAGS[lang]
    example_tag_data = EXAMPLE_TAG[lang]
    recipes_data = SEED_RECIPES[lang]
    memories_data = SEED_MEMORIES[lang]
    cookbook_data = SEED_COOKBOOK[lang]

    # --- Categories ---
    # Reuse existing categories by name; if not found, check if categories
    # already exist (from another language seed) and reuse by position
    categories = {}
    existing_cats = db.query(Category).order_by(Category.id).all()
    for i, name in enumerate(cat_names):
        existing = db.query(Category).filter(Category.name == name).first()
        if existing:
            categories[i] = existing
        elif i < len(existing_cats):
            # Reuse existing category at same position (other language equivalent)
            categories[i] = existing_cats[i]
        else:
            cat = Category(name=name, slug=slugify(name))
            db.add(cat)
            db.flush()
            categories[i] = cat

    # --- Tags (including Example tag) ---
    # Reuse existing tags by name OR by color (avoids duplicates across languages)
    tags = {}
    for i, (name, color) in enumerate(tag_list):
        existing = db.query(Tag).filter(Tag.name == name).first()
        if existing:
            tags[i] = existing
        else:
            # Check if a tag with same color exists (same tag in other language)
            by_color = db.query(Tag).filter(Tag.color == color).first()
            if by_color:
                tags[i] = by_color
            else:
                tag = Tag(name=name, color=color)
                db.add(tag)
                db.flush()
                tags[i] = tag

    # Example tag
    ex_name, ex_color = example_tag_data
    existing_ex = db.query(Tag).filter(Tag.name == ex_name).first()
    if existing_ex:
        example_tag = existing_ex
    else:
        by_color = db.query(Tag).filter(Tag.color == ex_color).first()
        if by_color:
            example_tag = by_color
        else:
            example_tag = Tag(name=ex_name, color=ex_color)
            db.add(example_tag)
            db.flush()

    # --- Recipes ---
    recipe_objects = []
    for r in recipes_data:
        photo_url = copy_seed_photo(r["photo"])

        recipe = Recipe(
            user_id=user_id,
            slug=f"{slugify(r['title'])}-u{user_id}",
            title=r["title"],
            description=r["description"],
            prep_time=r["prep_time"],
            cook_time=r["cook_time"],
            servings=r["servings"],
            rating=r["rating"],
            is_favorite=r.get("is_favorite", False),
            is_example=True,
            image_url=photo_url,
        )
        db.add(recipe)
        db.flush()

        # Ingredients
        for j, (qty, unit, name, note) in enumerate(r["ingredients"]):
            ing = Ingredient(
                recipe_id=recipe.id,
                quantity=parse_qty(qty),
                unit=unit,
                name=name,
                note=note,
                text=f"{qty} {unit} {name}".strip() + (f" ({note})" if note else ""),
                order_index=j
            )
            db.add(ing)

        # Steps
        for j, step_text in enumerate(r["steps"]):
            step = Step(
                recipe_id=recipe.id,
                text=step_text,
                order_index=j
            )
            db.add(step)

        # Categories (by index)
        for cat_idx in r.get("cat_indices", []):
            if cat_idx in categories:
                db.execute(insert(recipe_categories).values(
                    recipe_id=recipe.id,
                    category_id=categories[cat_idx].id
                ))

        # Tags (by index)
        for tag_idx in r.get("tag_indices", []):
            if tag_idx in tags:
                db.execute(insert(recipe_tags).values(
                    recipe_id=recipe.id,
                    tag_id=tags[tag_idx].id
                ))

        # Always add Example tag
        db.execute(insert(recipe_tags).values(
            recipe_id=recipe.id,
            tag_id=example_tag.id
        ))

        recipe_objects.append(recipe)

    db.flush()

    # --- Memories ---
    for m in memories_data:
        memory = Memory(
            user_id=user_id,
            recipe_id=recipe_objects[m["recipe_index"]].id if m["recipe_index"] is not None else None,
            title=m["title"],
            description=m["description"],
            event_date=m["event_date"],
            location=m.get("location", ""),
            is_example=True,
        )
        db.add(memory)
        db.flush()

        # Memory photos
        for order, (photo_file, caption) in enumerate(m.get("photos", [])):
            photo_url = copy_seed_photo(photo_file)
            if photo_url:
                photo = MemoryPhoto(
                    memory_id=memory.id,
                    image_url=photo_url,
                    caption=caption,
                    order_index=order,
                )
                db.add(photo)

    # --- Cookbook ---
    cover_1_url = copy_seed_photo(SEED_COOKBOOK["cover_1"])
    cover_2_url = copy_seed_photo(SEED_COOKBOOK["cover_2"])

    cookbook = Cookbook(
        user_id=user_id,
        name=cookbook_data["name"],
        description=cookbook_data["description"],
        note=cookbook_data["note"],
        cover_image_url=cover_1_url,
        cover_image_url_2=cover_2_url,
        is_example=True,
    )
    db.add(cookbook)
    db.flush()

    for order, idx in enumerate(SEED_COOKBOOK["recipe_indices"]):
        db.execute(insert(cookbook_recipes).values(
            cookbook_id=cookbook.id,
            recipe_id=recipe_objects[idx].id,
            order_index=order
        ))

    db.flush()

    return {
        "recipes": len(recipes_data),
        "memories": len(memories_data),
        "cookbooks": 1,
        "categories": len(cat_names),
        "tags": len(tag_list) + 1,
        "language": lang,
        "photos_copied": len(recipes_data) + sum(len(m["photos"]) for m in memories_data) + 2,
    }
