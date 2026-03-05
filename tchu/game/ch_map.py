"""Swiss railway map data for tCHu."""

from typing import List
from .station import Station
from .route import Route, Level
from .color import Color
from .trip import Trip
from .ticket import Ticket


# === Stations - Swiss Cities (34) ===

BAD = Station(0, "Baden")
BAL = Station(1, "Bâle")
BEL = Station(2, "Bellinzone")
BER = Station(3, "Berne")
BRI = Station(4, "Brigue")
BRU = Station(5, "Brusio")
COI = Station(6, "Coire")
DAV = Station(7, "Davos")
DEL = Station(8, "Delémont")
FRI = Station(9, "Fribourg")
GEN = Station(10, "Genève")
INT = Station(11, "Interlaken")
KRE = Station(12, "Kreuzlingen")
LAU = Station(13, "Lausanne")
LCF = Station(14, "La Chaux-de-Fonds")
LOC = Station(15, "Locarno")
LUC = Station(16, "Lucerne")
LUG = Station(17, "Lugano")
MAR = Station(18, "Martigny")
NEU = Station(19, "Neuchâtel")
OLT = Station(20, "Olten")
PFA = Station(21, "Pfäffikon")
SAR = Station(22, "Sargans")
SCE = Station(23, "Schaffhouse")
SCZ = Station(24, "Schwyz")
SIO = Station(25, "Sion")
SOL = Station(26, "Soleure")
STG = Station(27, "Saint-Gall")
VAD = Station(28, "Vaduz")
WAS = Station(29, "Wassen")
WIN = Station(30, "Winterthour")
YVE = Station(31, "Yverdon")
ZOU = Station(32, "Zoug")
ZUR = Station(33, "Zürich")

# === Stations - Neighboring Countries (17) ===

DE1 = Station(34, "Allemagne")
DE2 = Station(35, "Allemagne")
DE3 = Station(36, "Allemagne")
DE4 = Station(37, "Allemagne")
DE5 = Station(38, "Allemagne")
AT1 = Station(39, "Autriche")
AT2 = Station(40, "Autriche")
AT3 = Station(41, "Autriche")
IT1 = Station(42, "Italie")
IT2 = Station(43, "Italie")
IT3 = Station(44, "Italie")
IT4 = Station(45, "Italie")
IT5 = Station(46, "Italie")
FR1 = Station(47, "France")
FR2 = Station(48, "France")
FR3 = Station(49, "France")
FR4 = Station(50, "France")

# Country station groups
DE: List[Station] = [DE1, DE2, DE3, DE4, DE5]
AT: List[Station] = [AT1, AT2, AT3]
IT: List[Station] = [IT1, IT2, IT3, IT4, IT5]
FR: List[Station] = [FR1, FR2, FR3, FR4]

# All stations (51 total)
ALL_STATIONS: List[Station] = [
    BAD, BAL, BEL, BER, BRI, BRU, COI, DAV, DEL, FRI, GEN, INT, KRE, LAU, LCF, LOC, LUC,
    LUG, MAR, NEU, OLT, PFA, SAR, SCE, SCZ, SIO, SOL, STG, VAD, WAS, WIN, YVE, ZOU, ZUR,
    DE1, DE2, DE3, DE4, DE5, AT1, AT2, AT3, IT1, IT2, IT3, IT4, IT5, FR1, FR2, FR3, FR4
]

STATION_COUNT = len(ALL_STATIONS)


# === Routes (88 total) ===

ALL_ROUTES: List[Route] = [
    Route("AT1_STG_1", AT1, STG, 4, Level.UNDERGROUND, None),
    Route("AT2_VAD_1", AT2, VAD, 1, Level.UNDERGROUND, Color.RED),
    Route("BAD_BAL_1", BAD, BAL, 3, Level.UNDERGROUND, Color.RED),
    Route("BAD_OLT_1", BAD, OLT, 2, Level.OVERGROUND, Color.VIOLET),
    Route("BAD_ZUR_1", BAD, ZUR, 1, Level.OVERGROUND, Color.YELLOW),
    Route("BAL_DE1_1", BAL, DE1, 1, Level.UNDERGROUND, Color.BLUE),
    Route("BAL_DEL_1", BAL, DEL, 2, Level.UNDERGROUND, Color.YELLOW),
    Route("BAL_OLT_1", BAL, OLT, 2, Level.UNDERGROUND, Color.ORANGE),
    Route("BEL_LOC_1", BEL, LOC, 1, Level.UNDERGROUND, Color.BLACK),
    Route("BEL_LUG_1", BEL, LUG, 1, Level.UNDERGROUND, Color.RED),
    Route("BEL_LUG_2", BEL, LUG, 1, Level.UNDERGROUND, Color.YELLOW),
    Route("BEL_WAS_1", BEL, WAS, 4, Level.UNDERGROUND, None),
    Route("BEL_WAS_2", BEL, WAS, 4, Level.UNDERGROUND, None),
    Route("BER_FRI_1", BER, FRI, 1, Level.OVERGROUND, Color.ORANGE),
    Route("BER_FRI_2", BER, FRI, 1, Level.OVERGROUND, Color.YELLOW),
    Route("BER_INT_1", BER, INT, 3, Level.OVERGROUND, Color.BLUE),
    Route("BER_LUC_1", BER, LUC, 4, Level.OVERGROUND, None),
    Route("BER_LUC_2", BER, LUC, 4, Level.OVERGROUND, None),
    Route("BER_NEU_1", BER, NEU, 2, Level.OVERGROUND, Color.RED),
    Route("BER_SOL_1", BER, SOL, 2, Level.OVERGROUND, Color.BLACK),
    Route("BRI_INT_1", BRI, INT, 2, Level.UNDERGROUND, Color.WHITE),
    Route("BRI_IT5_1", BRI, IT5, 3, Level.UNDERGROUND, Color.GREEN),
    Route("BRI_LOC_1", BRI, LOC, 6, Level.UNDERGROUND, None),
    Route("BRI_SIO_1", BRI, SIO, 3, Level.UNDERGROUND, Color.BLACK),
    Route("BRI_WAS_1", BRI, WAS, 4, Level.UNDERGROUND, Color.RED),
    Route("BRU_COI_1", BRU, COI, 5, Level.UNDERGROUND, None),
    Route("BRU_DAV_1", BRU, DAV, 4, Level.UNDERGROUND, Color.BLUE),
    Route("BRU_IT2_1", BRU, IT2, 2, Level.UNDERGROUND, Color.GREEN),
    Route("COI_DAV_1", COI, DAV, 2, Level.UNDERGROUND, Color.VIOLET),
    Route("COI_SAR_1", COI, SAR, 1, Level.UNDERGROUND, Color.WHITE),
    Route("COI_WAS_1", COI, WAS, 5, Level.UNDERGROUND, None),
    Route("DAV_AT3_1", DAV, AT3, 3, Level.UNDERGROUND, None),
    Route("DAV_IT1_1", DAV, IT1, 3, Level.UNDERGROUND, None),
    Route("DAV_SAR_1", DAV, SAR, 3, Level.UNDERGROUND, Color.BLACK),
    Route("DE2_SCE_1", DE2, SCE, 1, Level.OVERGROUND, Color.YELLOW),
    Route("DE3_KRE_1", DE3, KRE, 1, Level.OVERGROUND, Color.ORANGE),
    Route("DE4_KRE_1", DE4, KRE, 1, Level.OVERGROUND, Color.WHITE),
    Route("DE5_STG_1", DE5, STG, 2, Level.OVERGROUND, None),
    Route("DEL_FR4_1", DEL, FR4, 2, Level.UNDERGROUND, Color.BLACK),
    Route("DEL_LCF_1", DEL, LCF, 3, Level.UNDERGROUND, Color.WHITE),
    Route("DEL_SOL_1", DEL, SOL, 1, Level.UNDERGROUND, Color.VIOLET),
    Route("FR1_MAR_1", FR1, MAR, 2, Level.UNDERGROUND, None),
    Route("FR2_GEN_1", FR2, GEN, 1, Level.OVERGROUND, Color.YELLOW),
    Route("FR3_LCF_1", FR3, LCF, 2, Level.UNDERGROUND, Color.GREEN),
    Route("FRI_LAU_1", FRI, LAU, 3, Level.OVERGROUND, Color.RED),
    Route("FRI_LAU_2", FRI, LAU, 3, Level.OVERGROUND, Color.VIOLET),
    Route("GEN_LAU_1", GEN, LAU, 4, Level.OVERGROUND, Color.BLUE),
    Route("GEN_LAU_2", GEN, LAU, 4, Level.OVERGROUND, Color.WHITE),
    Route("GEN_YVE_1", GEN, YVE, 6, Level.OVERGROUND, None),
    Route("INT_LUC_1", INT, LUC, 4, Level.OVERGROUND, Color.VIOLET),
    Route("IT3_LUG_1", IT3, LUG, 2, Level.UNDERGROUND, Color.WHITE),
    Route("IT4_LOC_1", IT4, LOC, 2, Level.UNDERGROUND, Color.ORANGE),
    Route("KRE_SCE_1", KRE, SCE, 3, Level.OVERGROUND, Color.VIOLET),
    Route("KRE_STG_1", KRE, STG, 1, Level.OVERGROUND, Color.GREEN),
    Route("KRE_WIN_1", KRE, WIN, 2, Level.OVERGROUND, Color.YELLOW),
    Route("LAU_MAR_1", LAU, MAR, 4, Level.UNDERGROUND, Color.ORANGE),
    Route("LAU_NEU_1", LAU, NEU, 4, Level.OVERGROUND, None),
    Route("LCF_NEU_1", LCF, NEU, 1, Level.UNDERGROUND, Color.ORANGE),
    Route("LCF_YVE_1", LCF, YVE, 3, Level.UNDERGROUND, Color.YELLOW),
    Route("LOC_LUG_1", LOC, LUG, 1, Level.UNDERGROUND, Color.VIOLET),
    Route("LUC_OLT_1", LUC, OLT, 3, Level.OVERGROUND, Color.GREEN),
    Route("LUC_SCZ_1", LUC, SCZ, 1, Level.OVERGROUND, Color.BLUE),
    Route("LUC_ZOU_1", LUC, ZOU, 1, Level.OVERGROUND, Color.ORANGE),
    Route("LUC_ZOU_2", LUC, ZOU, 1, Level.OVERGROUND, Color.YELLOW),
    Route("MAR_SIO_1", MAR, SIO, 2, Level.UNDERGROUND, Color.GREEN),
    Route("NEU_SOL_1", NEU, SOL, 4, Level.OVERGROUND, Color.GREEN),
    Route("NEU_YVE_1", NEU, YVE, 2, Level.OVERGROUND, Color.BLACK),
    Route("OLT_SOL_1", OLT, SOL, 1, Level.OVERGROUND, Color.BLUE),
    Route("OLT_ZUR_1", OLT, ZUR, 3, Level.OVERGROUND, Color.WHITE),
    Route("PFA_SAR_1", PFA, SAR, 3, Level.UNDERGROUND, Color.YELLOW),
    Route("PFA_SCZ_1", PFA, SCZ, 1, Level.OVERGROUND, Color.VIOLET),
    Route("PFA_STG_1", PFA, STG, 3, Level.OVERGROUND, Color.ORANGE),
    Route("PFA_ZUR_1", PFA, ZUR, 2, Level.OVERGROUND, Color.BLUE),
    Route("SAR_VAD_1", SAR, VAD, 1, Level.UNDERGROUND, Color.ORANGE),
    Route("SCE_WIN_1", SCE, WIN, 1, Level.OVERGROUND, Color.BLACK),
    Route("SCE_WIN_2", SCE, WIN, 1, Level.OVERGROUND, Color.WHITE),
    Route("SCE_ZUR_1", SCE, ZUR, 3, Level.OVERGROUND, Color.ORANGE),
    Route("SCZ_WAS_1", SCZ, WAS, 2, Level.UNDERGROUND, Color.GREEN),
    Route("SCZ_WAS_2", SCZ, WAS, 2, Level.UNDERGROUND, Color.YELLOW),
    Route("SCZ_ZOU_1", SCZ, ZOU, 1, Level.OVERGROUND, Color.BLACK),
    Route("SCZ_ZOU_2", SCZ, ZOU, 1, Level.OVERGROUND, Color.WHITE),
    Route("STG_VAD_1", STG, VAD, 2, Level.UNDERGROUND, Color.BLUE),
    Route("STG_WIN_1", STG, WIN, 3, Level.OVERGROUND, Color.RED),
    Route("STG_ZUR_1", STG, ZUR, 4, Level.OVERGROUND, Color.BLACK),
    Route("WIN_ZUR_1", WIN, ZUR, 1, Level.OVERGROUND, Color.BLUE),
    Route("WIN_ZUR_2", WIN, ZUR, 1, Level.OVERGROUND, Color.VIOLET),
    Route("ZOU_ZUR_1", ZOU, ZUR, 1, Level.OVERGROUND, Color.GREEN),
    Route("ZOU_ZUR_2", ZOU, ZUR, 1, Level.OVERGROUND, Color.RED),
]


# === Helper function for multi-destination tickets ===

def _ticket_to_neighbors(from_stations: List[Station], de: int, at: int, it: int, fr: int) -> Ticket:
    """Create a ticket from stations to neighboring countries."""
    trips: List[Trip] = []
    if de != 0:
        trips.extend(Trip.all(from_stations, DE, de))
    if at != 0:
        trips.extend(Trip.all(from_stations, AT, at))
    if it != 0:
        trips.extend(Trip.all(from_stations, IT, it))
    if fr != 0:
        trips.extend(Trip.all(from_stations, FR, fr))
    return Ticket.create(trips)


# Country-to-country tickets (pre-built for reuse)
_DE_TO_NEIGHBORS = _ticket_to_neighbors(DE, 0, 5, 13, 5)
_AT_TO_NEIGHBORS = _ticket_to_neighbors(AT, 5, 0, 6, 14)
_IT_TO_NEIGHBORS = _ticket_to_neighbors(IT, 13, 6, 0, 11)
_FR_TO_NEIGHBORS = _ticket_to_neighbors(FR, 5, 14, 11, 0)


# === Tickets (46 total) ===

ALL_TICKETS: List[Ticket] = [
    # City-to-city tickets (34)
    Ticket.single(BAL, BER, 5),
    Ticket.single(BAL, BRI, 10),
    Ticket.single(BAL, STG, 8),
    Ticket.single(BER, COI, 10),
    Ticket.single(BER, LUG, 12),
    Ticket.single(BER, SCZ, 5),
    Ticket.single(BER, ZUR, 6),
    Ticket.single(FRI, LUC, 5),
    Ticket.single(GEN, BAL, 13),
    Ticket.single(GEN, BER, 8),
    Ticket.single(GEN, SIO, 10),
    Ticket.single(GEN, ZUR, 14),
    Ticket.single(INT, WIN, 7),
    Ticket.single(KRE, ZUR, 3),
    Ticket.single(LAU, INT, 7),
    Ticket.single(LAU, LUC, 8),
    Ticket.single(LAU, STG, 13),
    Ticket.single(LCF, BER, 3),
    Ticket.single(LCF, LUC, 7),
    Ticket.single(LCF, ZUR, 8),
    Ticket.single(LUC, VAD, 6),
    Ticket.single(LUC, ZUR, 2),
    Ticket.single(LUG, COI, 10),
    Ticket.single(NEU, WIN, 9),
    Ticket.single(OLT, SCE, 5),
    Ticket.single(SCE, MAR, 15),
    Ticket.single(SCE, STG, 4),
    Ticket.single(SCE, ZOU, 3),
    Ticket.single(STG, BRU, 9),
    Ticket.single(WIN, SCZ, 3),
    Ticket.single(ZUR, BAL, 4),
    Ticket.single(ZUR, BRU, 11),
    Ticket.single(ZUR, LUG, 9),
    Ticket.single(ZUR, VAD, 6),

    # City to country tickets (4)
    _ticket_to_neighbors([BER], 6, 11, 8, 5),
    _ticket_to_neighbors([COI], 6, 3, 5, 12),
    _ticket_to_neighbors([LUG], 12, 13, 2, 14),
    _ticket_to_neighbors([ZUR], 3, 7, 11, 7),

    # Country to country tickets (8 = 2 of each)
    _DE_TO_NEIGHBORS, _DE_TO_NEIGHBORS,
    _AT_TO_NEIGHBORS, _AT_TO_NEIGHBORS,
    _IT_TO_NEIGHBORS, _IT_TO_NEIGHBORS,
    _FR_TO_NEIGHBORS, _FR_TO_NEIGHBORS,
]


# === Public API ===

def stations() -> List[Station]:
    """Return all stations in the Swiss map."""
    return list(ALL_STATIONS)


def routes() -> List[Route]:
    """Return all routes in the Swiss map."""
    return list(ALL_ROUTES)


def tickets() -> List[Ticket]:
    """Return all tickets in the Swiss map."""
    return list(ALL_TICKETS)
