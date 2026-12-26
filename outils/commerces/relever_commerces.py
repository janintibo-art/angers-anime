"""Relève les vrais commerces d'Angers à Mûrs-Érigné et range chacun dans un des métiers du jeu (metiers.py).

Utilisation :  python3 outils/commerces/relever_commerces.py places.json commerces.json
  places.json    : les lieux d'Overture Maps (Meta, Foursquare, BrightQuery… ; licences CDLA-Permissive 2.0 et Apache 2.0),
                   téléchargés ici s'il n'existe pas encore. Dépendances : pip install pyarrow shapely
  commerces.json : [x, z, métier, sûreté, rue, numéro, vrai nom] ; le vrai nom ne sert qu'à vérifier, il n'entre pas dans le jeu.

Un vrai disquaire devient un disquaire du jeu, à la même adresse ; son nom, lui, est inventé (poser_commerces.py).
Sûreté : 2, il a pignon sur rue à coup sûr ; 1, il n'a peut-être qu'une plaque ou un salon chez lui, on ne lui donne une
vitrine que si la façade est déjà commerçante.
"""
import json
import math
import os
import re
import sys
import unicodedata

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, "..")]
import construire_ville as cv  # noqa: E402
import etendue  # noqa: E402

ZONE = (-0.5860, -0.5030, 47.3870, 47.4860) if etendue.ZONE == "sud" else etendue.ICI["ign"]      # ouest, est, sud, nord
VERSION = "2026-12-16.0"

# Du classement d'Overture à celui du jeu ; un point d'interrogation : pas toujours une vitrine.
CLASSES = {
    "boulangerie": "bakery",
    "patissier": "chocolatier dessert_shop cupcake_shop candy_store donut_shop",
    "traiteur": "delicatessen specialty_foods_store herb_and_spice_store caterer?",
    "sandwicherie": "sandwich_shop bagel_shop salad_bar",
    "glacier": "ice_cream_shop",
    "bistrot": "diner bistro french_restaurant brasserie restaurant steakhouse european_restaurant vegetarian_restaurant health_food_restaurant seafood_restaurant "
               "buffet_restaurant comfort_food_restaurant molecular_gastronomy_restaurant bar_and_grill_restaurant german_restaurant canteen",
    "pizzeria": "pizza_restaurant italian_restaurant",
    "burger": "burger_restaurant american_restaurant fast_food_restaurant hot_dog_restaurant chicken_restaurant",
    "kebab": "doner_kebab_restaurant greek_restaurant lebanese_restaurant syrian_restaurant halal_restaurant",
    "japonais": "sushi_restaurant japanese_restaurant korean_restaurant",
    "asiatique": "asian_restaurant vietnamese_restaurant chinese_restaurant thai_restaurant cambodian_restaurant asian_fusion_restaurant wok_restaurant",
    "monde": "indian_restaurant african_restaurant moroccan_restaurant persian_restaurant ethiopian_restaurant mexican_restaurant taco_restaurant "
             "brazilian_restaurant peruvian_restaurant hawaiian_restaurant mediterranean_restaurant",
    "creperie": "pancake_house",
    "bar": "bar beer_bar sports_bar irish_pub pub cocktail_bar lounge hookah_bar wine_bar tapas_bar beer_garden brewery nightlife_venue",
    "boite": "dance_club",
    "cafe": "cafe coffee_shop",
    "salon_the": "tea_room bubble_tea_shop cat_cafe",
    "superette": "grocery_store convenience_store discount_store organic_grocery_store frozen_foods_store food_and_beverage_store",
    "primeur": "produce_store greengrocer farmers_market",
    "boucherie": "butcher_shop",
    "poissonnerie": "fishmonger",
    "fromager": "cheese_shop",
    "caviste": "liquor_store beer_wine_spirits_store winery? wine_wholesaler beverage_supplier?",
    "tabac": "tobacco_shop bar_tabac newspaper_and_magazines_store",
    "vapoteuse": "smoke_and_vape_store cannabis_dispensary",
    "mode": "clothing_store womens_clothing_store fashion_boutique fashion_and_apparel_store department_store",
    "mode_homme": "mens_clothing_store",
    "mode_enfant": "childrens_clothing_store",
    "lingerie": "lingerie_store",
    "mariee": "bridal_shop costume_store",
    "bijouterie": "jewelry_store watch_store gold_buyer coin_dealer",
    "opticien": "eyewear_store optometry?",
    "chaussures": "shoe_store",
    "maroquinerie": "fashion_accessories_store leather_goods_store",
    "friperie": "second_hand_clothing_store",
    "brocante": "second_hand_store antique_store flea_market auction_house",
    "librairie": "bookstore used_bookstore office_supply_store",
    "bd": "comic_books_store",
    "disquaire": "music_and_dvd_store vinyl_record_store",
    "instruments": "musical_instrument_store music_school?",
    "jeux_video": "video_game_store",
    "jouets": "toy_store hobby_shop",
    "mercerie": "arts_crafts_and_hobby_store craft_store fabric_store sewing_and_alterations? party_supply_store",
    "galerie": "framing_store art_gallery artist_studio?",
    "photographe": "camera_and_photography_store photography_service? event_photography_service?",
    "telephonie": "electronics_store computer_store mobile_phone_store mobile_phone_repair it_service_and_computer_repair? telecommunications_service",
    "electromenager": "audio_visual_equipment_store appliance_store appliance_repair_service?",
    "deco": "furniture_store home_goods_store lighting_store mattress_store linen_store window_treatment_store furniture_accessory_store furniture_reupholstery interior_design?",
    "quincaillerie": "hardware_store home_improvement_store do_it_yourself_store paint_store hardware_home_and_garden_store building_supply_store? window_supplier?",
    "fleuriste": "florist nursery_and_gardening_store",
    "cadeaux": "gift_shop flowers_and_gifts_store",
    "coiffeur": "hair_salon hair_stylist",
    "barbier": "barber",
    "institut": "beauty_salon personal_or_beauty_service? skin_care_and_makeup esthetician hair_removal laser_hair_removal waxing tanning_salon spa? massage_therapy? health_spa medical_spa? permanent_makeup",
    "onglerie": "nail_salon",
    "tatoueur": "tattoo_and_piercing tattoo",
    "parfumerie": "beauty_supply_store cosmetics_and_fragrance_store hair_supply_store wig_store personal_care_and_beauty_store",
    "cordonnier": "shoe_repair key_and_locksmith",
    "pressing": "laundromat laundry_service dry_cleaning",
    "pharmacie": "pharmacy drugstore",
    "audition": "hearing_aid_store medical_supply_store",
    "animalerie": "pet_store reptile_store pet_groomer veterinarian? animal_hospital? veterinary_care?",
    "banque": "bank bank_or_credit_union currency_exchange",
    "assurance": "insurance_agency",
    "immobilier": "real_estate_agent real_estate_service? property_management? apartment_agent",
    "voyages": "travel_agent travel_service? tour_operator?",
    "auto_ecole": "driving_school",
    "bureau": "employment_agency temp_agency coworking_space? advertising_agency? web_designer? graphic_designer? architect? accountant? notary_public?",
    "imprimerie": "printing_service t_shirt_printing_service",
    "poste": "post_office shipping_center",
    "velo": "bike_store bike_rental bike_repair_maintenance",
    "sport": "sporting_goods_store outdoor_store sportswear_store dancewear_store hockey_equipment_store",
    "salle_sport": "gym? yoga_studio? pilates_studio? dance_studio? boxing_gym? boxing_class? fitness_studio?",
    "garage": "automotive_repair auto_body_shop tire_shop auto_dealer used_auto_dealer car_window_tinting auto_glass_service auto_customization motorcycle_repair scooter_dealer "
              "emissions_inspection auto_parts_store auto_detailing? car_rental_service?",
    "hotel": "hotel hostel inn lodge? lodging?",
    "pompes_funebres": "funeral_service",
}
METIER = {c.rstrip("?"): (m, 1 if c.endswith("?") else 2) for m, v in CLASSES.items() for c in v.split()}
SECOURS = {"shopping", None, "professional_service", "corporate_or_business_office", "personal_or_beauty_service"}

# Le nom en dit parfois plus long que la classe : premier motif trouvé, premier servi.
NOMS = [(re.compile(m), v) for m, v in [
    (r"\bvinyle|\bdisqu|\brecord", "disquaire"), (r"\bpiano|\bluthi|\bguitar|\binstrument de mus", "instruments"), (r"\bcycles?\b|\bvelos?\b", "velo"),
    (r"\bmanga|\bbd\b|bande dessinee|\bcomics", "bd"), (r"\bfromag|\bcremer", "fromager"), (r"\bpoissonn|\bmaree\b|\becailler", "poissonnerie"),
    (r"\bboucher|\bcharcut", "boucherie"), (r"\bboulang|\bfournil|\bpainbox", "boulangerie"), (r"\bpatiss|\bchocolat|\bconfis|\bbiscuit|\bmacaron", "patissier"),
    (r"\btabac|\bpresse\b|\bmaison de la presse", "tabac"), (r"\bcaves?\b|\bcavist|\bvins?\b|\bnicolas\b", "caviste"), (r"\bkebab|\btacos\b|\bdoner|\bistanbul", "kebab"),
    (r"\bburger|\bfast ?food|\bfried\b", "burger"), (r"\bpizz", "pizzeria"), (r"\bcrep(e|erie)", "creperie"), (r"\bsushi|\btokyo|\bramen|\bjapon", "japonais"),
    (r"\bcouscous|\btajine|\bindien|\bbollywood|\bmarrakech", "monde"), (r"\bfleur|\bflor(e|a|iste)\b", "fleuriste"), (r"\bpompes? funebres?|\bfuneraire|\bmarbrerie", "pompes_funebres"),
    (r"\boptic|\blunett", "opticien"), (r"\baudit(ion|ika)|\baudioproth", "audition"), (r"\bpharmaci", "pharmacie"), (r"\bcoiff", "coiffeur"), (r"\bbarb(er|ier)", "barbier"),
    (r"\bongle|\bnails?\b", "onglerie"), (r"\btattoo|\btatou", "tatoueur"), (r"\bpressing|\blaverie|\blavomat", "pressing"), (r"\bcordonn", "cordonnier"),
    (r"\bvapo|\bcbd\b|\bclope|\be ?cig", "vapoteuse"), (r"\bphoto", "photographe"), (r"\bimprim|\brepro\b", "imprimerie"), (r"\bauto ?ecole|\becole de conduite", "auto_ecole"),
    (r"\bbijou|\bhorlog|\bjoaill|\bachat or\b", "bijouterie"), (r"\bchauss", "chaussures"), (r"\bmaroquin", "maroquinerie"), (r"\bliterie|\bcuisines?\b|\bmeuble|\bdecoration", "deco"),
    (r"\blibrair", "librairie"), (r"\bbrocant|\bantiquit", "brocante"), (r"\bfrip", "friperie"), (r"\bjeux? video|\bmicromania|\bgamecash", "jeux_video"),
    (r"\bjou(et|ets)\b", "jouets"), (r"\bepicerie\b", "superette"), (r"\bcadre|\bencadre", "galerie"), (r"\bmercerie|\btissus?\b|\blaines?\b", "mercerie"),
    (r"\binterim|\badecco|\bmanpower|\brandstad", "bureau"), (r"\bcontrole technique|\bauto ?controle", "garage"),
]]
# Pas de vitrine à celui qui travaille chez l'habitant, au distributeur, à la borne de retrait.
SANS_VITRINE = re.compile(r"domicile|distributeur|\batm\b|\blocker|\bdrive\b|\bparking|food ?truck|\bmobile\b|\bitinerant|association|syndicat|federation|\bmairie|\becole (maternelle|primaire|elementaire)")
GRANDS = re.compile(r"\b(super ?u|hyper ?u|u express|carrefour|lidl|intermarche|leclerc|aldi|monoprix|geant|netto|leader price|casino supermarche)\b")


def norme(t):
    t = "".join(c for c in unicodedata.normalize("NFD", (t or "").lower().replace("œ", "oe")) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def telecharger(sortie):
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.fs as pfs
    from shapely import wkb
    ouest, est, sud, nord = ZONE
    jeu = ds.dataset("overturemaps-us-west-2/release/%s/theme=places/type=place/" % VERSION, filesystem=pfs.S3FileSystem(anonymous=True, region="us-west-2"), format="parquet")
    filtre = (pc.field("bbox", "xmin") < est) & (pc.field("bbox", "xmax") > ouest) & (pc.field("bbox", "ymin") < nord) & (pc.field("bbox", "ymax") > sud)
    lieux = []
    for r in jeu.to_table(filter=filtre).to_pylist():
        g = wkb.loads(r.pop("geometry"))
        lieux.append({**r, "x": g.x, "y": g.y})
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(lieux, f, ensure_ascii=False, default=str)


def metier_de(r):
    """Le métier d'un lieu et sa sûreté ; None s'il n'a rien d'une boutique."""
    nom = norme((r["names"] or {}).get("primary"))
    marque = norme(((r.get("brand") or {}).get("names") or {}).get("primary"))
    classe = (r["taxonomy"] or {}).get("primary")
    if SANS_VITRINE.search(nom) or r["operating_status"] == "permanently_closed" or classe == "atm":
        return None
    if GRANDS.search(nom + " " + marque):
        return "superette", 2
    lu = next((m for motif, m in NOMS if motif.search(nom)), None)
    trouve = METIER.get(classe)
    if trouve is None:
        return (lu, 2) if lu and classe in SECOURS else None
    if lu and lu != trouve[0]:
        # Le nom l'emporte dans une même famille ; un restaurant « La Cave » reste un restaurant.
        manger = {"bistrot", "pizzeria", "burger", "kebab", "japonais", "asiatique", "monde", "creperie", "sandwicherie", "bar", "cafe", "salon_the"}
        if trouve[0] in manger and lu not in manger or trouve[0] in ("superette", "hotel", "banque", "assurance") and lu not in ("boucherie", "fromager", "caviste"):
            return trouve
        return lu, max(trouve[1], 2 if lu not in ("photographe", "coiffeur", "onglerie") else trouve[1])
    return trouve


def adresse(r):
    a = (r["addresses"] or [{}])[0].get("freeform") or ""
    m = re.match(r"\s*(\d+)\s*(bis|ter|quater|[a-d]\b)?\s*[,-]?\s*(.*)", a, re.I)
    return (norme(m.group(3)), int(m.group(1))) if m else (norme(a), 0)


def main():
    places, sortie = sys.argv[1:3]
    if not os.path.exists(places):
        telecharger(places)
    with open(places, encoding="utf-8") as f:
        lieux = json.load(f)
    res, vus = [], {}
    # Les plus sûrs d'abord : un même commerce est souvent connu de deux sources, à deux places voisines.
    for r in sorted(lieux, key=lambda r: -(r["confidence"] or 0)):
        if (r["confidence"] or 0) < 0.3:
            continue
        m = metier_de(r)
        if m is None:
            continue
        x, z = (r["x"] - cv.LON0) * cv.MX, (cv.LAT0 - r["y"]) * cv.MZ
        rue, numero = adresse(r)
        nom = norme(r["names"]["primary"])
        mots = {w for w in nom.split() if len(w) > 2 and w not in ("angers", "les", "des", "the")}
        double = False
        for x2, z2, m2, mots2, rue2, numero2 in vus.get((round(x / 60), round(z / 60)), []):
            meme = mots & mots2 and len(mots & mots2) >= 0.5 * min(len(mots), len(mots2) or 1)
            if meme and math.dist((x, z), (x2, z2)) < 90 or m2 == m[0] and rue == rue2 and numero and numero == numero2:
                double = True
        if double:
            continue
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                vus.setdefault((round(x / 60) + i, round(z / 60) + j), []).append((x, z, m[0], mots, rue, numero))
        res.append([round(x, 1), round(z, 1), m[0], m[1], rue, numero, r["names"]["primary"]])
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
    import collections
    c = collections.Counter(r[2] for r in res)
    print(len(lieux), "lieux,", len(res), "commerces de", len(c), "métiers :", c.most_common())


if __name__ == "__main__":
    main()
