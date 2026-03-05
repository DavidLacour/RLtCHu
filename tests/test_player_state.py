"""Tests for the PlayerState class - ported from Java PlayerStateTest.java"""

import pytest
import random
from tchu.game.player_state import PlayerState
from tchu.game.station import Station
from tchu.game.route import Route, Level
from tchu.game.color import Color
from tchu.game.card import Card
from tchu.game.ticket import Ticket
from tchu.game.trip import Trip
from tchu.game.sorted_bag import SortedBag


RANDOM_ITERATIONS = 100
RANDOM_SEED = 2021
INITIAL_CARD_COUNT = 4
TOTAL_CAR_COUNT = 40


COLORS = [
    Color.BLACK, Color.VIOLET, Color.BLUE, Color.GREEN,
    Color.YELLOW, Color.ORANGE, Color.RED, Color.WHITE
]

CAR_CARDS = [
    Card.BLACK, Card.VIOLET, Card.BLUE, Card.GREEN,
    Card.YELLOW, Card.ORANGE, Card.RED, Card.WHITE
]


def six_of_each_card() -> SortedBag:
    """Create a SortedBag with 6 of each card type including locomotive."""
    cards = {}
    for card in CAR_CARDS:
        cards[card] = 6
    cards[Card.LOCOMOTIVE] = 6
    return SortedBag(cards)


def six_of_kbyrl() -> SortedBag:
    """Create a SortedBag with 6 of BLACK, BLUE, YELLOW, RED, and LOCOMOTIVE."""
    return SortedBag({
        Card.BLACK: 6,
        Card.BLUE: 6,
        Card.YELLOW: 6,
        Card.RED: 6,
        Card.LOCOMOTIVE: 6,
    })


def kbyr() -> set:
    """Return set of colors KBYR (Black, Blue, Yellow, Red)."""
    return {Color.BLACK, Color.BLUE, Color.YELLOW, Color.RED}


def shuffled_cards(rng: random.Random) -> list:
    """Return a shuffled list of cards (6 of each)."""
    cards = list(six_of_each_card())
    rng.shuffle(cards)
    return cards


def routes_with_total_length(length: int) -> list:
    """Create a list of length-1 routes with total length equal to given value."""
    routes = []
    for i in range(length):
        s1 = Station(2 * i, f"From{i}")
        s2 = Station(2 * i + 1, f"To{i}")
        routes.append(Route(f"r{i}", s1, s2, 1, Level.OVERGROUND, Color.ORANGE))
    return routes


class ChMap:
    """Swiss map for testing."""

    def __init__(self):
        # Stations - cities
        self.BAD = Station(0, "Baden")
        self.BAL = Station(1, "Bale")
        self.BEL = Station(2, "Bellinzone")
        self.BER = Station(3, "Berne")
        self.BRI = Station(4, "Brigue")
        self.BRU = Station(5, "Brusio")
        self.COI = Station(6, "Coire")
        self.DAV = Station(7, "Davos")
        self.DEL = Station(8, "Delemont")
        self.FRI = Station(9, "Fribourg")
        self.GEN = Station(10, "Geneve")
        self.INT = Station(11, "Interlaken")
        self.KRE = Station(12, "Kreuzlingen")
        self.LAU = Station(13, "Lausanne")
        self.LCF = Station(14, "La Chaux-de-Fonds")
        self.LOC = Station(15, "Locarno")
        self.LUC = Station(16, "Lucerne")
        self.LUG = Station(17, "Lugano")
        self.MAR = Station(18, "Martigny")
        self.NEU = Station(19, "Neuchatel")
        self.OLT = Station(20, "Olten")
        self.PFA = Station(21, "Pfaffikon")
        self.SAR = Station(22, "Sargans")
        self.SCE = Station(23, "Schaffhouse")
        self.SCZ = Station(24, "Schwyz")
        self.SIO = Station(25, "Sion")
        self.SOL = Station(26, "Soleure")
        self.STG = Station(27, "Saint-Gall")
        self.VAD = Station(28, "Vaduz")
        self.WAS = Station(29, "Wassen")
        self.WIN = Station(30, "Winterthour")
        self.YVE = Station(31, "Yverdon")
        self.ZOU = Station(32, "Zoug")
        self.ZUR = Station(33, "Zurich")

        # Stations - countries
        self.DE1 = Station(34, "Allemagne")
        self.DE2 = Station(35, "Allemagne")
        self.DE3 = Station(36, "Allemagne")
        self.DE4 = Station(37, "Allemagne")
        self.DE5 = Station(38, "Allemagne")
        self.AT1 = Station(39, "Autriche")
        self.AT2 = Station(40, "Autriche")
        self.AT3 = Station(41, "Autriche")
        self.IT1 = Station(42, "Italie")
        self.IT2 = Station(43, "Italie")
        self.IT3 = Station(44, "Italie")
        self.IT4 = Station(45, "Italie")
        self.IT5 = Station(46, "Italie")
        self.FR1 = Station(47, "France")
        self.FR2 = Station(48, "France")
        self.FR3 = Station(49, "France")
        self.FR4 = Station(50, "France")

        self.DE = [self.DE1, self.DE2, self.DE3, self.DE4, self.DE5]
        self.AT = [self.AT1, self.AT2, self.AT3]
        self.IT = [self.IT1, self.IT2, self.IT3, self.IT4, self.IT5]
        self.FR = [self.FR1, self.FR2, self.FR3, self.FR4]

        # Routes
        self.AT1_STG_1 = Route("AT1_STG_1", self.AT1, self.STG, 4, Level.UNDERGROUND, None)
        self.AT2_VAD_1 = Route("AT2_VAD_1", self.AT2, self.VAD, 1, Level.UNDERGROUND, Color.RED)
        self.BAD_BAL_1 = Route("BAD_BAL_1", self.BAD, self.BAL, 3, Level.UNDERGROUND, Color.RED)
        self.BAD_OLT_1 = Route("BAD_OLT_1", self.BAD, self.OLT, 2, Level.OVERGROUND, Color.VIOLET)
        self.BAD_ZUR_1 = Route("BAD_ZUR_1", self.BAD, self.ZUR, 1, Level.OVERGROUND, Color.YELLOW)
        self.BAL_DE1_1 = Route("BAL_DE1_1", self.BAL, self.DE1, 1, Level.UNDERGROUND, Color.BLUE)
        self.BAL_DEL_1 = Route("BAL_DEL_1", self.BAL, self.DEL, 2, Level.UNDERGROUND, Color.YELLOW)
        self.BAL_OLT_1 = Route("BAL_OLT_1", self.BAL, self.OLT, 2, Level.UNDERGROUND, Color.ORANGE)
        self.BEL_LOC_1 = Route("BEL_LOC_1", self.BEL, self.LOC, 1, Level.UNDERGROUND, Color.BLACK)
        self.BEL_LUG_1 = Route("BEL_LUG_1", self.BEL, self.LUG, 1, Level.UNDERGROUND, Color.RED)
        self.BEL_LUG_2 = Route("BEL_LUG_2", self.BEL, self.LUG, 1, Level.UNDERGROUND, Color.YELLOW)
        self.BEL_WAS_1 = Route("BEL_WAS_1", self.BEL, self.WAS, 4, Level.UNDERGROUND, None)
        self.BEL_WAS_2 = Route("BEL_WAS_2", self.BEL, self.WAS, 4, Level.UNDERGROUND, None)
        self.BER_FRI_1 = Route("BER_FRI_1", self.BER, self.FRI, 1, Level.OVERGROUND, Color.ORANGE)
        self.BER_FRI_2 = Route("BER_FRI_2", self.BER, self.FRI, 1, Level.OVERGROUND, Color.YELLOW)
        self.BER_INT_1 = Route("BER_INT_1", self.BER, self.INT, 3, Level.OVERGROUND, Color.BLUE)
        self.BER_LUC_1 = Route("BER_LUC_1", self.BER, self.LUC, 4, Level.OVERGROUND, None)
        self.BER_LUC_2 = Route("BER_LUC_2", self.BER, self.LUC, 4, Level.OVERGROUND, None)
        self.BER_NEU_1 = Route("BER_NEU_1", self.BER, self.NEU, 2, Level.OVERGROUND, Color.RED)
        self.BER_SOL_1 = Route("BER_SOL_1", self.BER, self.SOL, 2, Level.OVERGROUND, Color.BLACK)
        self.BRI_INT_1 = Route("BRI_INT_1", self.BRI, self.INT, 2, Level.UNDERGROUND, Color.WHITE)
        self.BRI_IT5_1 = Route("BRI_IT5_1", self.BRI, self.IT5, 3, Level.UNDERGROUND, Color.GREEN)
        self.BRI_LOC_1 = Route("BRI_LOC_1", self.BRI, self.LOC, 6, Level.UNDERGROUND, None)
        self.BRI_SIO_1 = Route("BRI_SIO_1", self.BRI, self.SIO, 3, Level.UNDERGROUND, Color.BLACK)
        self.BRI_WAS_1 = Route("BRI_WAS_1", self.BRI, self.WAS, 4, Level.UNDERGROUND, Color.RED)
        self.BRU_COI_1 = Route("BRU_COI_1", self.BRU, self.COI, 5, Level.UNDERGROUND, None)
        self.BRU_DAV_1 = Route("BRU_DAV_1", self.BRU, self.DAV, 4, Level.UNDERGROUND, Color.BLUE)
        self.BRU_IT2_1 = Route("BRU_IT2_1", self.BRU, self.IT2, 2, Level.UNDERGROUND, Color.GREEN)
        self.COI_DAV_1 = Route("COI_DAV_1", self.COI, self.DAV, 2, Level.UNDERGROUND, Color.VIOLET)
        self.COI_SAR_1 = Route("COI_SAR_1", self.COI, self.SAR, 1, Level.UNDERGROUND, Color.WHITE)
        self.COI_WAS_1 = Route("COI_WAS_1", self.COI, self.WAS, 5, Level.UNDERGROUND, None)
        self.DAV_AT3_1 = Route("DAV_AT3_1", self.DAV, self.AT3, 3, Level.UNDERGROUND, None)
        self.DAV_IT1_1 = Route("DAV_IT1_1", self.DAV, self.IT1, 3, Level.UNDERGROUND, None)
        self.DAV_SAR_1 = Route("DAV_SAR_1", self.DAV, self.SAR, 3, Level.UNDERGROUND, Color.BLACK)
        self.DE2_SCE_1 = Route("DE2_SCE_1", self.DE2, self.SCE, 1, Level.OVERGROUND, Color.YELLOW)
        self.DE3_KRE_1 = Route("DE3_KRE_1", self.DE3, self.KRE, 1, Level.OVERGROUND, Color.ORANGE)
        self.DE4_KRE_1 = Route("DE4_KRE_1", self.DE4, self.KRE, 1, Level.OVERGROUND, Color.WHITE)
        self.DE5_STG_1 = Route("DE5_STG_1", self.DE5, self.STG, 2, Level.OVERGROUND, None)
        self.DEL_FR4_1 = Route("DEL_FR4_1", self.DEL, self.FR4, 2, Level.UNDERGROUND, Color.BLACK)
        self.DEL_LCF_1 = Route("DEL_LCF_1", self.DEL, self.LCF, 3, Level.UNDERGROUND, Color.WHITE)
        self.DEL_SOL_1 = Route("DEL_SOL_1", self.DEL, self.SOL, 1, Level.UNDERGROUND, Color.VIOLET)
        self.FR1_MAR_1 = Route("FR1_MAR_1", self.FR1, self.MAR, 2, Level.UNDERGROUND, None)
        self.FR2_GEN_1 = Route("FR2_GEN_1", self.FR2, self.GEN, 1, Level.OVERGROUND, Color.YELLOW)
        self.FR3_LCF_1 = Route("FR3_LCF_1", self.FR3, self.LCF, 2, Level.UNDERGROUND, Color.GREEN)
        self.FRI_LAU_1 = Route("FRI_LAU_1", self.FRI, self.LAU, 3, Level.OVERGROUND, Color.RED)
        self.FRI_LAU_2 = Route("FRI_LAU_2", self.FRI, self.LAU, 3, Level.OVERGROUND, Color.VIOLET)
        self.GEN_LAU_1 = Route("GEN_LAU_1", self.GEN, self.LAU, 4, Level.OVERGROUND, Color.BLUE)
        self.GEN_LAU_2 = Route("GEN_LAU_2", self.GEN, self.LAU, 4, Level.OVERGROUND, Color.WHITE)
        self.GEN_YVE_1 = Route("GEN_YVE_1", self.GEN, self.YVE, 6, Level.OVERGROUND, None)
        self.INT_LUC_1 = Route("INT_LUC_1", self.INT, self.LUC, 4, Level.OVERGROUND, Color.VIOLET)
        self.IT3_LUG_1 = Route("IT3_LUG_1", self.IT3, self.LUG, 2, Level.UNDERGROUND, Color.WHITE)
        self.IT4_LOC_1 = Route("IT4_LOC_1", self.IT4, self.LOC, 2, Level.UNDERGROUND, Color.ORANGE)
        self.KRE_SCE_1 = Route("KRE_SCE_1", self.KRE, self.SCE, 3, Level.OVERGROUND, Color.VIOLET)
        self.KRE_STG_1 = Route("KRE_STG_1", self.KRE, self.STG, 1, Level.OVERGROUND, Color.GREEN)
        self.KRE_WIN_1 = Route("KRE_WIN_1", self.KRE, self.WIN, 2, Level.OVERGROUND, Color.YELLOW)
        self.LAU_MAR_1 = Route("LAU_MAR_1", self.LAU, self.MAR, 4, Level.UNDERGROUND, Color.ORANGE)
        self.LAU_NEU_1 = Route("LAU_NEU_1", self.LAU, self.NEU, 4, Level.OVERGROUND, None)
        self.LCF_NEU_1 = Route("LCF_NEU_1", self.LCF, self.NEU, 1, Level.UNDERGROUND, Color.ORANGE)
        self.LCF_YVE_1 = Route("LCF_YVE_1", self.LCF, self.YVE, 3, Level.UNDERGROUND, Color.YELLOW)
        self.LOC_LUG_1 = Route("LOC_LUG_1", self.LOC, self.LUG, 1, Level.UNDERGROUND, Color.VIOLET)
        self.LUC_OLT_1 = Route("LUC_OLT_1", self.LUC, self.OLT, 3, Level.OVERGROUND, Color.GREEN)
        self.LUC_SCZ_1 = Route("LUC_SCZ_1", self.LUC, self.SCZ, 1, Level.OVERGROUND, Color.BLUE)
        self.LUC_ZOU_1 = Route("LUC_ZOU_1", self.LUC, self.ZOU, 1, Level.OVERGROUND, Color.ORANGE)
        self.LUC_ZOU_2 = Route("LUC_ZOU_2", self.LUC, self.ZOU, 1, Level.OVERGROUND, Color.YELLOW)
        self.MAR_SIO_1 = Route("MAR_SIO_1", self.MAR, self.SIO, 2, Level.UNDERGROUND, Color.GREEN)
        self.NEU_SOL_1 = Route("NEU_SOL_1", self.NEU, self.SOL, 4, Level.OVERGROUND, Color.GREEN)
        self.NEU_YVE_1 = Route("NEU_YVE_1", self.NEU, self.YVE, 2, Level.OVERGROUND, Color.BLACK)
        self.OLT_SOL_1 = Route("OLT_SOL_1", self.OLT, self.SOL, 1, Level.OVERGROUND, Color.BLUE)
        self.OLT_ZUR_1 = Route("OLT_ZUR_1", self.OLT, self.ZUR, 3, Level.OVERGROUND, Color.WHITE)
        self.PFA_SAR_1 = Route("PFA_SAR_1", self.PFA, self.SAR, 3, Level.UNDERGROUND, Color.YELLOW)
        self.PFA_SCZ_1 = Route("PFA_SCZ_1", self.PFA, self.SCZ, 1, Level.OVERGROUND, Color.VIOLET)
        self.PFA_STG_1 = Route("PFA_STG_1", self.PFA, self.STG, 3, Level.OVERGROUND, Color.ORANGE)
        self.PFA_ZUR_1 = Route("PFA_ZUR_1", self.PFA, self.ZUR, 2, Level.OVERGROUND, Color.BLUE)
        self.SAR_VAD_1 = Route("SAR_VAD_1", self.SAR, self.VAD, 1, Level.UNDERGROUND, Color.ORANGE)
        self.SCE_WIN_1 = Route("SCE_WIN_1", self.SCE, self.WIN, 1, Level.OVERGROUND, Color.BLACK)
        self.SCE_WIN_2 = Route("SCE_WIN_2", self.SCE, self.WIN, 1, Level.OVERGROUND, Color.WHITE)
        self.SCE_ZUR_1 = Route("SCE_ZUR_1", self.SCE, self.ZUR, 3, Level.OVERGROUND, Color.ORANGE)
        self.SCZ_WAS_1 = Route("SCZ_WAS_1", self.SCZ, self.WAS, 2, Level.UNDERGROUND, Color.GREEN)
        self.SCZ_WAS_2 = Route("SCZ_WAS_2", self.SCZ, self.WAS, 2, Level.UNDERGROUND, Color.YELLOW)
        self.SCZ_ZOU_1 = Route("SCZ_ZOU_1", self.SCZ, self.ZOU, 1, Level.OVERGROUND, Color.BLACK)
        self.SCZ_ZOU_2 = Route("SCZ_ZOU_2", self.SCZ, self.ZOU, 1, Level.OVERGROUND, Color.WHITE)
        self.STG_VAD_1 = Route("STG_VAD_1", self.STG, self.VAD, 2, Level.UNDERGROUND, Color.BLUE)
        self.STG_WIN_1 = Route("STG_WIN_1", self.STG, self.WIN, 3, Level.OVERGROUND, Color.RED)
        self.STG_ZUR_1 = Route("STG_ZUR_1", self.STG, self.ZUR, 4, Level.OVERGROUND, Color.BLACK)
        self.WIN_ZUR_1 = Route("WIN_ZUR_1", self.WIN, self.ZUR, 1, Level.OVERGROUND, Color.BLUE)
        self.WIN_ZUR_2 = Route("WIN_ZUR_2", self.WIN, self.ZUR, 1, Level.OVERGROUND, Color.VIOLET)
        self.ZOU_ZUR_1 = Route("ZOU_ZUR_1", self.ZOU, self.ZUR, 1, Level.OVERGROUND, Color.GREEN)
        self.ZOU_ZUR_2 = Route("ZOU_ZUR_2", self.ZOU, self.ZUR, 1, Level.OVERGROUND, Color.RED)

        self.ALL_ROUTES = [
            self.AT1_STG_1, self.AT2_VAD_1, self.BAD_BAL_1, self.BAD_OLT_1, self.BAD_ZUR_1, self.BAL_DE1_1,
            self.BAL_DEL_1, self.BAL_OLT_1, self.BEL_LOC_1, self.BEL_LUG_1, self.BEL_LUG_2, self.BEL_WAS_1,
            self.BEL_WAS_2, self.BER_FRI_1, self.BER_FRI_2, self.BER_INT_1, self.BER_LUC_1, self.BER_LUC_2,
            self.BER_NEU_1, self.BER_SOL_1, self.BRI_INT_1, self.BRI_IT5_1, self.BRI_LOC_1, self.BRI_SIO_1,
            self.BRI_WAS_1, self.BRU_COI_1, self.BRU_DAV_1, self.BRU_IT2_1, self.COI_DAV_1, self.COI_SAR_1,
            self.COI_WAS_1, self.DAV_AT3_1, self.DAV_IT1_1, self.DAV_SAR_1, self.DE2_SCE_1, self.DE3_KRE_1,
            self.DE4_KRE_1, self.DE5_STG_1, self.DEL_FR4_1, self.DEL_LCF_1, self.DEL_SOL_1, self.FR1_MAR_1,
            self.FR2_GEN_1, self.FR3_LCF_1, self.FRI_LAU_1, self.FRI_LAU_2, self.GEN_LAU_1, self.GEN_LAU_2,
            self.GEN_YVE_1, self.INT_LUC_1, self.IT3_LUG_1, self.IT4_LOC_1, self.KRE_SCE_1, self.KRE_STG_1,
            self.KRE_WIN_1, self.LAU_MAR_1, self.LAU_NEU_1, self.LCF_NEU_1, self.LCF_YVE_1, self.LOC_LUG_1,
            self.LUC_OLT_1, self.LUC_SCZ_1, self.LUC_ZOU_1, self.LUC_ZOU_2, self.MAR_SIO_1, self.NEU_SOL_1,
            self.NEU_YVE_1, self.OLT_SOL_1, self.OLT_ZUR_1, self.PFA_SAR_1, self.PFA_SCZ_1, self.PFA_STG_1,
            self.PFA_ZUR_1, self.SAR_VAD_1, self.SCE_WIN_1, self.SCE_WIN_2, self.SCE_ZUR_1, self.SCZ_WAS_1,
            self.SCZ_WAS_2, self.SCZ_ZOU_1, self.SCZ_ZOU_2, self.STG_VAD_1, self.STG_WIN_1, self.STG_ZUR_1,
            self.WIN_ZUR_1, self.WIN_ZUR_2, self.ZOU_ZUR_1, self.ZOU_ZUR_2
        ]

        # Tickets
        self.BAL_BER = Ticket(self.BAL, self.BER, 5)
        self.BAL_BRI = Ticket(self.BAL, self.BRI, 10)
        self.BAL_STG = Ticket(self.BAL, self.STG, 8)
        self.BER_COI = Ticket(self.BER, self.COI, 10)
        self.BER_LUG = Ticket(self.BER, self.LUG, 12)
        self.BER_SCZ = Ticket(self.BER, self.SCZ, 5)
        self.BER_ZUR = Ticket(self.BER, self.ZUR, 6)
        self.FRI_LUC = Ticket(self.FRI, self.LUC, 5)
        self.GEN_BAL = Ticket(self.GEN, self.BAL, 13)
        self.GEN_BER = Ticket(self.GEN, self.BER, 8)
        self.GEN_SIO = Ticket(self.GEN, self.SIO, 10)
        self.GEN_ZUR = Ticket(self.GEN, self.ZUR, 14)
        self.INT_WIN = Ticket(self.INT, self.WIN, 7)
        self.KRE_ZUR = Ticket(self.KRE, self.ZUR, 3)
        self.LAU_INT = Ticket(self.LAU, self.INT, 7)
        self.LAU_LUC = Ticket(self.LAU, self.LUC, 8)
        self.LAU_STG = Ticket(self.LAU, self.STG, 13)
        self.LCF_BER = Ticket(self.LCF, self.BER, 3)
        self.LCF_LUC = Ticket(self.LCF, self.LUC, 7)
        self.LCF_ZUR = Ticket(self.LCF, self.ZUR, 8)
        self.LUC_VAD = Ticket(self.LUC, self.VAD, 6)
        self.LUC_ZUR = Ticket(self.LUC, self.ZUR, 2)
        self.LUG_COI = Ticket(self.LUG, self.COI, 10)
        self.NEU_WIN = Ticket(self.NEU, self.WIN, 9)
        self.OLT_SCE = Ticket(self.OLT, self.SCE, 5)
        self.SCE_MAR = Ticket(self.SCE, self.MAR, 15)
        self.SCE_STG = Ticket(self.SCE, self.STG, 4)
        self.SCE_ZOU = Ticket(self.SCE, self.ZOU, 3)
        self.STG_BRU = Ticket(self.STG, self.BRU, 9)
        self.WIN_SCZ = Ticket(self.WIN, self.SCZ, 3)
        self.ZUR_BAL = Ticket(self.ZUR, self.BAL, 4)
        self.ZUR_BRU = Ticket(self.ZUR, self.BRU, 11)
        self.ZUR_LUG = Ticket(self.ZUR, self.LUG, 9)
        self.ZUR_VAD = Ticket(self.ZUR, self.VAD, 6)

        # Country tickets
        self.BER_C = self._ticket_to_neighbors([self.BER], 6, 11, 8, 5)
        self.COI_C = self._ticket_to_neighbors([self.COI], 6, 3, 5, 12)
        self.LUG_C = self._ticket_to_neighbors([self.LUG], 12, 13, 2, 14)
        self.ZUR_C = self._ticket_to_neighbors([self.ZUR], 3, 7, 11, 7)
        self.DE_C = self._ticket_to_neighbors(self.DE, 0, 5, 13, 5)
        self.AT_C = self._ticket_to_neighbors(self.AT, 5, 0, 6, 14)
        self.IT_C = self._ticket_to_neighbors(self.IT, 13, 6, 0, 11)
        self.FR_C = self._ticket_to_neighbors(self.FR, 5, 14, 11, 0)

        self.ALL_TICKETS = [
            self.BAL_BER, self.BAL_BRI, self.BAL_STG, self.BER_COI, self.BER_LUG, self.BER_SCZ,
            self.BER_ZUR, self.FRI_LUC, self.GEN_BAL, self.GEN_BER, self.GEN_SIO, self.GEN_ZUR,
            self.INT_WIN, self.KRE_ZUR, self.LAU_INT, self.LAU_LUC, self.LAU_STG, self.LCF_BER,
            self.LCF_LUC, self.LCF_ZUR, self.LUC_VAD, self.LUC_ZUR, self.LUG_COI, self.NEU_WIN,
            self.OLT_SCE, self.SCE_MAR, self.SCE_STG, self.SCE_ZOU, self.STG_BRU, self.WIN_SCZ,
            self.ZUR_BAL, self.ZUR_BRU, self.ZUR_LUG, self.ZUR_VAD,
            self.BER_C, self.COI_C, self.LUG_C, self.ZUR_C,
            self.DE_C, self.DE_C, self.AT_C, self.AT_C, self.IT_C, self.IT_C, self.FR_C, self.FR_C
        ]

    def _ticket_to_neighbors(self, from_stations, de, at, it, fr):
        """Create a ticket to neighboring countries."""
        trips = []
        if de != 0:
            trips.extend(Trip.all(from_stations, self.DE, de))
        if at != 0:
            trips.extend(Trip.all(from_stations, self.AT, at))
        if it != 0:
            trips.extend(Trip.all(from_stations, self.IT, it))
        if fr != 0:
            trips.extend(Trip.all(from_stations, self.FR, fr))
        return Ticket(trips)


class TestPlayerState:
    """Tests for the PlayerState class."""

    def test_player_state_initial_returns_correct_initial_state(self):
        """Test that initial() creates correct initial state."""
        initial_cards = SortedBag.of_count(INITIAL_CARD_COUNT, Card.BLUE)
        s = PlayerState.initial(initial_cards)

        assert s.tickets() == SortedBag()
        assert s.cards() == initial_cards
        assert list(s.routes) == []
        assert s.car_count() == TOTAL_CAR_COUNT
        assert s.claim_points() == 0
        assert s.ticket_points() == 0
        assert s.final_points() == 0

    def test_player_state_with_added_ticket_adds_ticket(self):
        """Test that with_added_tickets adds tickets correctly."""
        ch_map = ChMap()
        tickets = ch_map.ALL_TICKETS

        for batch_size in range(1, 5):
            player_state = PlayerState(
                ticket_count=0,
                card_count=0,
                routes=(),
                _tickets=SortedBag(),
                _cards=SortedBag(),
            )
            i = 0
            while i + batch_size < len(tickets):
                next_i = i + batch_size
                tickets_to_add = tickets[i:next_i]
                player_state = player_state.with_added_tickets(SortedBag.of_list(tickets_to_add))
                expected_tickets = SortedBag.of_list(tickets[:next_i])
                assert player_state.tickets() == expected_tickets
                i = next_i

    def test_player_state_with_added_card_adds_card(self):
        """Test that with_added_card adds cards correctly."""
        rng = random.Random(RANDOM_SEED)
        cards = shuffled_cards(rng)

        player_state = PlayerState(
            ticket_count=0,
            card_count=0,
            routes=(),
            _tickets=SortedBag(),
            _cards=SortedBag(),
        )

        for i, card in enumerate(cards):
            player_state = player_state.with_added_card(card)
            expected_cards = SortedBag.of_list(cards[:i + 1])
            assert player_state.cards() == expected_cards

    def test_player_state_with_added_cards_adds_cards(self):
        """Test that with_added_cards adds cards correctly."""
        rng = random.Random(RANDOM_SEED)
        cards = shuffled_cards(rng)

        for batch_size in range(1, 5):
            player_state = PlayerState(
                ticket_count=0,
                card_count=0,
                routes=(),
                _tickets=SortedBag(),
                _cards=SortedBag(),
            )
            i = 0
            while i + batch_size < len(cards):
                next_i = i + batch_size
                cards_to_add = cards[i:next_i]
                player_state = player_state.with_added_cards(SortedBag.of_list(cards_to_add))
                expected_cards = SortedBag.of_list(cards[:next_i])
                assert player_state.cards() == expected_cards
                i = next_i

    def test_player_state_can_claim_route_works_when_not_enough_cars(self):
        """Test can_claim_route when player doesn't have enough cars."""
        ch_map = ChMap()
        cards = six_of_each_card()

        for route in ch_map.ALL_ROUTES:
            for used_cars in range(30, 41):
                routes = routes_with_total_length(used_cars)
                player_state = PlayerState(
                    ticket_count=0,
                    card_count=len(cards),
                    routes=tuple(routes),
                    _tickets=SortedBag(),
                    _cards=cards,
                )
                available_cars = TOTAL_CAR_COUNT - used_cars

                claimable = available_cars >= route.length
                assert player_state.can_claim_route(route) == claimable

    def test_player_state_possible_claim_cards_works_for_overground_colored_route(self):
        """Test possible_claim_cards for overground colored routes."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        route_id = "id"

        empty_player_state = PlayerState(
            ticket_count=0, card_count=0, routes=(),
            _tickets=SortedBag(), _cards=SortedBag(),
        )
        full_player_state = PlayerState(
            ticket_count=0, card_count=len(six_of_each_card()), routes=(),
            _tickets=SortedBag(), _cards=six_of_each_card(),
        )

        for i, color in enumerate(COLORS):
            card = CAR_CARDS[i]
            for length in range(1, 7):
                r = Route(route_id, s1, s2, length, Level.OVERGROUND, color)

                assert empty_player_state.possible_claim_cards(r) == []
                expected = [SortedBag.of_count(length, card)]
                assert full_player_state.possible_claim_cards(r) == expected

    def test_player_state_possible_claim_cards_works_on_overground_neutral_route(self):
        """Test possible_claim_cards for overground neutral routes."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        route_id = "id"

        empty_player_state = PlayerState(
            ticket_count=0, card_count=0, routes=(),
            _tickets=SortedBag(), _cards=SortedBag(),
        )
        kbyrl_player_state = PlayerState(
            ticket_count=0, card_count=len(six_of_kbyrl()), routes=(),
            _tickets=SortedBag(), _cards=six_of_kbyrl(),
        )
        full_player_state = PlayerState(
            ticket_count=0, card_count=len(six_of_each_card()), routes=(),
            _tickets=SortedBag(), _cards=six_of_each_card(),
        )

        for length in range(1, 7):
            r = Route(route_id, s1, s2, length, Level.OVERGROUND, None)

            assert empty_player_state.possible_claim_cards(r) == []

            expected_kbyrl = [
                SortedBag.of_count(length, Card.BLACK),
                SortedBag.of_count(length, Card.BLUE),
                SortedBag.of_count(length, Card.YELLOW),
                SortedBag.of_count(length, Card.RED),
            ]
            assert kbyrl_player_state.possible_claim_cards(r) == expected_kbyrl

            expected_full = [
                SortedBag.of_count(length, Card.BLACK),
                SortedBag.of_count(length, Card.VIOLET),
                SortedBag.of_count(length, Card.BLUE),
                SortedBag.of_count(length, Card.GREEN),
                SortedBag.of_count(length, Card.YELLOW),
                SortedBag.of_count(length, Card.ORANGE),
                SortedBag.of_count(length, Card.RED),
                SortedBag.of_count(length, Card.WHITE),
            ]
            assert full_player_state.possible_claim_cards(r) == expected_full

    def test_player_state_possible_claim_cards_works_on_underground_colored_route(self):
        """Test possible_claim_cards for underground colored routes."""
        s1 = Station(0, "Lausanne")
        s2 = Station(1, "EPFL")
        route_id = "id"

        empty_player_state = PlayerState(
            ticket_count=0, card_count=0, routes=(),
            _tickets=SortedBag(), _cards=SortedBag(),
        )
        kbyrl_player_state = PlayerState(
            ticket_count=0, card_count=len(six_of_kbyrl()), routes=(),
            _tickets=SortedBag(), _cards=six_of_kbyrl(),
        )
        full_player_state = PlayerState(
            ticket_count=0, card_count=len(six_of_each_card()), routes=(),
            _tickets=SortedBag(), _cards=six_of_each_card(),
        )

        for i, color in enumerate(COLORS):
            card = CAR_CARDS[i]
            for length in range(1, 7):
                r = Route(route_id, s1, s2, length, Level.UNDERGROUND, color)

                assert empty_player_state.possible_claim_cards(r) == []

                expected_full = []
                for locomotives in range(length + 1):
                    cars = length - locomotives
                    expected_full.append(SortedBag({card: cars, Card.LOCOMOTIVE: locomotives}))
                assert full_player_state.possible_claim_cards(r) == expected_full

                if color in kbyr():
                    assert kbyrl_player_state.possible_claim_cards(r) == expected_full
                else:
                    expected_kbyrl = [SortedBag.of_count(length, Card.LOCOMOTIVE)]
                    assert kbyrl_player_state.possible_claim_cards(r) == expected_kbyrl

    def test_player_state_possible_additional_cards_fails_with_invalid_additional_cards_count(self):
        """Test that possible_additional_cards fails with invalid count."""
        player_state = PlayerState(
            ticket_count=0, card_count=0, routes=(),
            _tickets=SortedBag(), _cards=SortedBag(),
        )

        for additional_cards_count in [-1, 0, 4, 5, 6]:
            with pytest.raises(ValueError):
                player_state.possible_additional_cards(
                    additional_cards_count,
                    SortedBag.of(Card.BLUE),
                    SortedBag.of_count(3, Card.RED)
                )

    def test_player_state_with_claimed_route_works(self):
        """Test that with_claimed_route correctly claims routes."""
        ch_map = ChMap()
        cards = six_of_kbyrl()

        player_state = PlayerState(
            ticket_count=0, card_count=len(cards), routes=(),
            _tickets=SortedBag(), _cards=cards,
        )

        r1 = Route("AT2_VAD_1", ch_map.AT2, ch_map.VAD, 1, Level.UNDERGROUND, Color.RED)
        c1 = SortedBag.of(Card.LOCOMOTIVE)
        player_state = player_state.with_claimed_route(r1, c1)
        cards = cards.difference(c1)
        assert player_state.cards() == cards
        assert set(player_state.routes) == {r1}

        r2 = Route("BAL_OLT_1", ch_map.BAL, ch_map.OLT, 2, Level.UNDERGROUND, Color.ORANGE)
        # Use YELLOW cards since we don't have orange in KBYRL
        c2 = SortedBag.of_count(2, Card.LOCOMOTIVE)  # Using locomotives for orange route
        player_state = player_state.with_claimed_route(r2, c2)
        cards = cards.difference(c2)
        assert player_state.cards() == cards
        assert set(player_state.routes) == {r1, r2}
