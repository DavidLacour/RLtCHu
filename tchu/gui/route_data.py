"""Route segment coordinate data extracted from map.css."""

# Route segment data: route_id -> [(x, y, rotation), ...]
# Format: "STATION1_STATION2_LEVEL_SEGMENT" -> (x, y, rotation)
ROUTE_SEGMENTS = {
    # Baden - Basel
    "BAD_BAL_1": [(497, 123, 27), (457, 107, 17), (415, 105, -8)],
    # Baden - Olten
    "BAD_OLT_1": [(505, 158, -30), (468, 180, -30)],
    # Baden - Zurich
    "BAD_ZUR_1": [(560, 156, 26)],
    # Basel - Germany
    "BAL_DE1_1": [(382, 79, -81)],
    # Basel - Delemont
    "BAL_DEL_1": [(357, 143, -52), (325, 170, -28)],
    # Basel - Olten
    "BAL_OLT_1": [(393, 148, -114), (419, 182, -139)],
    # Bellinzona - Locarno
    "BEL_LOC_1": [(700, 596, -12)],
    # Bellinzona - Lugano
    "BEL_LUG_1": [(725, 622, -81)],
    "BEL_LUG_2": [(741, 625, -81)],
    # Bellinzona - Wassen
    "BEL_WAS_1": [(705, 564, -124), (682, 530, -124), (659, 494, -124), (636, 460, -124)],
    "BEL_WAS_2": [(718, 554, -124), (695, 520, -124), (672, 484, -124), (649, 450, -124)],
    # Berne - Fribourg
    "BER_FRI_1": [(309, 353, -40)],
    "BER_FRI_2": [(320, 366, -40)],
    # Berne - Interlaken
    "BER_INT_1": [(356, 367, 69), (377, 402, 45), (414, 422, 12)],
    # Berne - Neuchatel
    "BER_NEU_1": [(302, 323, 8), (261, 317, 8)],
    # Berne - Lucerne
    "BER_LUC_1": [(382, 328, 4), (424, 328, -8), (465, 320, -14), (505, 305, -24)],
    "BER_LUC_2": [(385, 344, 4), (428, 344, -9), (468, 336, -15), (509, 321, -24)],
    # Berne - Soleure
    "BER_SOL_1": [(352, 292, -84), (359, 249, -84)],
    # Brigue - Italy
    "BRI_IT5_1": [(497, 569, 56), (520, 604, 56), (544, 638, 56)],
    # Brigue - Interlaken
    "BRI_INT_1": [(453, 505, -113), (445, 464, -89)],
    # Brigue - Locarno
    "BRI_LOC_1": [(506, 527, -20), (545, 512, -20), (584, 496, -20), (616, 498, 66), (633, 537, 66), (649, 577, 66)],
    # Brigue - Sion
    "BRI_SIO_1": [(444, 559, -29), (403, 573, -7), (360, 572, 8)],
    # Brigue - Wassen
    "BRI_WAS_1": [(494, 506, -33), (529, 483, -33), (564, 461, -33), (598, 438, -33)],
    # Brusio - Coire
    "BRU_COI_1": [(949, 535, 54), (925, 502, 54), (901, 468, 54), (877, 434, 54), (852, 400, 54)],
    # Brusio - Davos
    "BRU_DAV_1": [(975, 525, 80), (968, 484, 80), (961, 444, 80), (954, 404, 80)],
    # Brusio - Italy
    "BRU_IT2_1": [(995, 589, 60), (1016, 626, 60)],
    # Coire - Davos
    "COI_DAV_1": [(871, 368, 0), (913, 369, 0)],
    # Coire - Sargans
    "COI_SAR_1": [(820, 336, 62)],
    # Coire - Wassen
    "COI_WAS_1": [(816, 398, -54), (788, 429, -44), (751, 449, -16), (710, 449, 18), (671, 433, 30)],
    # Davos - Italy
    "DAV_IT1_1": [(980, 382, 10), (1021, 389, 10), (1063, 395, 10)],
    # Davos - Austria
    "DAV_AT3_1": [(979, 356, -17), (1020, 342, -18), (1059, 329, -18)],
    # Davos - Sargans
    "DAV_SAR_1": [(918, 341, 37), (882, 319, 30), (842, 307, 3)],
    # Delemont - France
    "DEL_FR4_1": [(299, 149, -83), (303, 108, -83)],
    # Delemont - La Chaux-de-Fonds
    "DEL_LCF_1": [(262, 194, -18), (223, 211, -28), (187, 239, -52)],
    # Delemont - Soleure
    "DEL_SOL_1": [(327, 201, 18)],
    # Germany - Schaffhausen
    "DE2_SCE_1": [(637, 27, -28)],
    # Germany - Kreuzlingen
    "DE3_KRE_1": [(743, 43, 60)],
    "DE4_KRE_1": [(784, 51, -43)],
    # Germany - St. Gallen
    "DE5_STG_1": [(859, 103, -34), (824, 126, -34)],
    # France - Martigny
    "FR1_MAR_1": [(188, 686, -48), (215, 655, -48)],
    # France - Geneva
    "FR2_GEN_1": [(23, 622, -80)],
    # France - La Chaux-de-Fonds
    "FR3_LCF_1": [(96, 230, 28), (134, 249, 28)],
    # Fribourg - Lausanne
    "FRI_LAU_1": [(255, 396, -36), (223, 420, -36), (191, 444, -36)],
    "FRI_LAU_2": [(265, 408, -36), (233, 432, -36), (201, 456, -36)],
    # Geneva - Lausanne
    "GEN_LAU_1": [(33, 554, -77), (48, 513, -65), (90, 475, -18), (132, 465, -9)],
    "GEN_LAU_2": [(49, 559, -77), (64, 518, -65), (95, 490, -18), (136, 480, -8)],
    # Geneva - Yverdon
    "GEN_YVE_1": [(13, 548, -94), (12, 508, -93), (20, 466, -68), (43, 432, -45), (78, 407, -25), (119, 393, -11)],
    # Interlaken - Lucerne
    "INT_LUC_1": [(479, 426, -9), (518, 406, -44), (542, 373, -71), (549, 331, -94)],
    # Italy - Lugano
    "IT3_LUG_1": [(753, 694, -12), (723, 687, 79)],
    # Italy - Locarno
    "IT4_LOC_1": [(645, 678, 105), (655, 639, 105)],
    # Kreuzlingen - Schaffhausen
    "KRE_SCE_1": [(724, 65, 24), (683, 54, 8), (642, 50, 3)],
    # Kreuzlingen - St. Gallen
    "KRE_STG_1": [(778, 110, 64)],
    # Kreuzlingen - Winterthur
    "KRE_WIN_1": [(722, 94, -14), (681, 104, -14)],
    # La Chaux-de-Fonds - Neuchatel
    "LCF_NEU_1": [(192, 291, 36)],
    # La Chaux-de-Fonds - Yverdon
    "LCF_YVE_1": [(141, 284, -36), (117, 319, -75), (126, 359, -130)],
    # Lausanne - Martigny
    "LAU_MAR_1": [(193, 489, 26), (226, 514, 53), (242, 553, 85), (241, 595, 97)],
    # Lausanne - Neuchatel
    "LAU_NEU_1": [(170, 427, -56), (200, 395, -37), (236, 373, -29), (234, 341, 64)],
    # Locarno - Lugano
    "LOC_LUG_1": [(690, 628, 45)],
    # Lucerne - Olten
    "LUC_OLT_1": [(511, 282, -2), (471, 269, 39), (449, 232, 79)],
    # Lucerne - Schwyz
    "LUC_SCZ_1": [(582, 307, 17)],
    # Lucerne - Zug
    "LUC_ZOU_1": [(561, 260, -43)],
    "LUC_ZOU_2": [(572, 271, -43)],
    # Martigny - Sion
    "MAR_SIO_1": [(273, 615, -32), (305, 589, -44)],
    # Neuchatel - Soleure
    "NEU_SOL_1": [(224, 282, -78), (245, 244, -42), (283, 225, -16), (325, 221, 4)],
    # Neuchatel - Yverdon
    "NEU_YVE_1": [(189, 324, -13), (163, 354, -89)],
    # Austria - St. Gallen
    "AT1_STG_1": [(947, 204, 20), (908, 190, 20), (869, 176, 20), (830, 162, 20)],
    # Austria - Vaduz
    "AT2_VAD_1": [(883, 245, -7)],
    # Olten - Soleure
    "OLT_SOL_1": [(399, 213, -6)],
    # Olten - Zurich
    "OLT_ZUR_1": [(480, 200, -11), (522, 192, -11), (562, 184, -11)],
    # Pfaffikon - Sargans
    "PFA_SAR_1": [(692, 273, 56), (724, 299, 24), (766, 306, -1)],
    # Pfaffikon - Schwyz
    "PFA_SCZ_1": [(651, 280, 122)],
    # Pfaffikon - St. Gallen
    "PFA_STG_1": [(712, 232, -20), (751, 214, -32), (778, 182, -66)],
    # Pfaffikon - Zurich
    "PFA_ZUR_1": [(666, 216, 70), (634, 191, 6)],
    # Sargans - Vaduz
    "SAR_VAD_1": [(825, 278, -51)],
    # Schaffhausen - Winterthur
    "SCE_WIN_1": [(616, 87, 66)],
    "SCE_WIN_2": [(630, 81, 66)],
    # Schaffhausen - Zurich
    "SCE_ZUR_1": [(581, 59, -29), (560, 95, -89), (575, 135, -126)],
    # Schwyz - Wassen
    "SCZ_WAS_1": [(612, 347, 92), (612, 388, 90)],
    "SCZ_WAS_2": [(629, 348, 92), (629, 389, 91)],
    # Schwyz - Zug
    "SCZ_ZOU_1": [(606, 281, 72)],
    "SCZ_ZOU_2": [(621, 277, 72)],
    # St. Gallen - Vaduz
    "STG_VAD_1": [(807, 183, 63), (826, 220, 63)],
    # St. Gallen - Winterthur
    "STG_WIN_1": [(756, 138, -2), (715, 140, -2), (673, 133, 26)],
    # St. Gallen - Zurich
    "STG_ZUR_1": [(758, 155, -7), (717, 161, -7), (676, 166, -7), (634, 171, -7)],
    # Winterthur - Zurich
    "WIN_ZUR_1": [(611, 134, -52)],
    "WIN_ZUR_2": [(624, 143, -52)],
    # Zug - Zurich
    "ZOU_ZUR_1": [(589, 214, -92)],
    "ZOU_ZUR_2": [(604, 214, -92)],
}

# Segment dimensions
SEGMENT_WIDTH = 36
SEGMENT_HEIGHT = 12

# Map route IDs to segment keys
# Route ID format: "STATION1_STATION2_LEVEL" where stations are 3-letter codes
ROUTE_ID_TO_SEGMENT_KEY = {
    # This will be populated based on the actual route IDs from ch_map
}


def get_route_key_from_id(route_id: str) -> str:
    """Get the route segment key from route ID (e.g., 'BEL_LUG_1' -> 'BEL_LUG_1')."""
    # Route IDs are already in the correct format
    if route_id in ROUTE_SEGMENTS:
        return route_id
    return None


def get_route_key(station1: str, station2: str, level: int = 1) -> str:
    """Generate the route segment key from station names and level."""
    # Convert station names to 3-letter codes
    station_codes = {
        "Baden": "BAD",
        "Bâle": "BAL",
        "Bellinzone": "BEL",
        "Berne": "BER",
        "Brigue": "BRI",
        "Brusio": "BRU",
        "Coire": "COI",
        "Davos": "DAV",
        "Delémont": "DEL",
        "Fribourg": "FRI",
        "Genève": "GEN",
        "Interlaken": "INT",
        "Kreuzlingen": "KRE",
        "La Chaux-de-Fonds": "LCF",
        "Lausanne": "LAU",
        "Locarno": "LOC",
        "Lucerne": "LUC",
        "Lugano": "LUG",
        "Martigny": "MAR",
        "Neuchâtel": "NEU",
        "Olten": "OLT",
        "Pfäffikon": "PFA",
        "Saint-Gall": "STG",
        "Sargans": "SAR",
        "Schaffhouse": "SCE",
        "Schwyz": "SCZ",
        "Sion": "SIO",
        "Soleure": "SOL",
        "Vaduz": "VAD",
        "Wassen": "WAS",
        "Winterthour": "WIN",
        "Yverdon": "YVE",
        "Zoug": "ZOU",
        "Zürich": "ZUR",
        # Countries
        "Allemagne": "DE",
        "Autriche": "AT",
        "France": "FR",
        "Italie": "IT",
    }

    code1 = station_codes.get(station1, station1[:3].upper())
    code2 = station_codes.get(station2, station2[:3].upper())

    # Try both orderings
    key1 = f"{code1}_{code2}_{level}"
    key2 = f"{code2}_{code1}_{level}"

    if key1 in ROUTE_SEGMENTS:
        return key1
    elif key2 in ROUTE_SEGMENTS:
        return key2

    # For countries with numbers (DE1, AT1, etc.), try those patterns
    for suffix in ["1", "2", "3", "4", "5"]:
        for c1, c2 in [(code1, code2), (code2, code1)]:
            if c1 in ["DE", "AT", "FR", "IT"]:
                key = f"{c1}{suffix}_{c2}_{level}"
                if key in ROUTE_SEGMENTS:
                    return key
            if c2 in ["DE", "AT", "FR", "IT"]:
                key = f"{c1}_{c2}{suffix}_{level}"
                if key in ROUTE_SEGMENTS:
                    return key

    return None
