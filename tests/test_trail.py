"""Tests for the Trail class - ported from Java TrailTest.java"""

import pytest
from tchu.game.station import Station
from tchu.game.route import Route, Level
from tchu.game.color import Color
from tchu.game.trail import Trail


class ChRoutes:
    """Test routes for Switzerland map."""
    def __init__(self):
        # Stations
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


class TestTrail:
    """Tests for the Trail class."""

    def test_trail_longest_works_on_given_example(self):
        """Test longest trail on given example from the course."""
        s1 = Station(1, "Yverdon")
        s2 = Station(2, "Fribourg")
        s3 = Station(3, "Neuchatel")
        s4 = Station(4, "Berne")
        s5 = Station(5, "Lucerne")
        s6 = Station(6, "Soleure")

        routes = [
            Route("A", s3, s1, 2, Level.OVERGROUND, Color.BLACK),
            Route("B", s3, s6, 4, Level.OVERGROUND, Color.GREEN),
            Route("C", s4, s3, 2, Level.OVERGROUND, Color.RED),
            Route("D", s4, s6, 2, Level.OVERGROUND, Color.BLACK),
            Route("E", s4, s5, 4, Level.OVERGROUND, None),
            Route("F", s4, s2, 1, Level.OVERGROUND, Color.ORANGE),
        ]

        longest = Trail.longest(routes)
        assert longest.length == 13
        if s2 == longest.station1:
            assert longest.station2 == s5
        elif s2 == longest.station2:
            assert longest.station1 == s5
        else:
            assert False, f"Unexpected start station: {longest.station1}"

    def test_trail_longest_works_with_empty_routes(self):
        """Test longest trail with empty routes list."""
        longest = Trail.longest([])
        assert longest.length == 0
        assert longest.station1 is None
        assert longest.station2 is None

    def test_trail_longest_works_with_disconnected_routes(self):
        """Test longest trail with disconnected routes."""
        ch_routes = ChRoutes()
        routes = [
            ch_routes.SAR_VAD_1,
            ch_routes.BER_LUC_1,
            ch_routes.GEN_YVE_1,
            ch_routes.IT3_LUG_1,
        ]
        longest = Trail.longest(routes)
        assert longest.length == 6
        if longest.station1 == ch_routes.GEN:
            assert longest.station2 == ch_routes.YVE
        elif longest.station1 == ch_routes.YVE:
            assert longest.station2 == ch_routes.GEN
        else:
            assert False, f"Unexpected start station: {longest.station1}"

    def test_trail_longest_works_with_single_cycle(self):
        """Test longest trail with a single cycle."""
        ch_routes = ChRoutes()
        routes = [
            ch_routes.FRI_LAU_1,
            ch_routes.BER_FRI_1,
            ch_routes.BER_LUC_1,
            ch_routes.INT_LUC_1,
            ch_routes.BRI_INT_1,
            ch_routes.BRI_SIO_1,
            ch_routes.MAR_SIO_1,
            ch_routes.LAU_MAR_1,
        ]
        longest = Trail.longest(routes)
        assert longest.length == 23

    def test_trail_longest_works_with_double_cycle(self):
        """Test longest trail with a double cycle."""
        ch_routes = ChRoutes()
        routes = [
            ch_routes.BER_SOL_1,
            ch_routes.OLT_SOL_1,
            ch_routes.LUC_OLT_1,
            ch_routes.INT_LUC_1,
            ch_routes.BER_INT_1,
            ch_routes.BER_LUC_1,
        ]
        longest = Trail.longest(routes)
        assert longest.length == 17

    def test_trail_longest_works_with_triple_cycle(self):
        """Test longest trail with a triple cycle."""
        ch_routes = ChRoutes()
        routes = [
            ch_routes.SCE_ZUR_1,
            ch_routes.SCE_WIN_1,
            ch_routes.WIN_ZUR_1,
            ch_routes.STG_ZUR_1,
            ch_routes.PFA_STG_1,
            ch_routes.PFA_ZUR_1,
            ch_routes.ZOU_ZUR_1,
            ch_routes.LUC_ZOU_1,
            ch_routes.LUC_OLT_1,
            ch_routes.OLT_ZUR_1,
            ch_routes.BAD_ZUR_1,
        ]
        longest = Trail.longest(routes)
        assert longest.length == 23

    def test_trail_longest_works_on_known_example_1(self):
        """Test longest trail on known example 1."""
        routes = ChRoutes()

        routes_r = [
            routes.FR2_GEN_1, routes.GEN_LAU_1, routes.LAU_MAR_1,
            routes.MAR_SIO_1, routes.BRI_SIO_1, routes.BRI_IT5_1,
            routes.LAU_NEU_1, routes.FRI_LAU_1, routes.BER_FRI_1,
            routes.BER_LUC_1, routes.LUC_ZOU_1, routes.ZOU_ZUR_1,
            routes.STG_ZUR_1, routes.DE5_STG_1, routes.STG_VAD_1,
        ]

        routes_g = [
            routes.BER_NEU_1, routes.BER_SOL_1, routes.OLT_SOL_1,
            routes.BAD_OLT_1, routes.BAD_ZUR_1, routes.WIN_ZUR_1,
            routes.PFA_ZUR_1, routes.LUC_OLT_1, routes.LUC_SCZ_1,
            routes.SCZ_WAS_1, routes.BEL_WAS_1, routes.BEL_LUG_1,
            routes.COI_WAS_1, routes.COI_SAR_1, routes.COI_DAV_1,
            routes.DAV_AT3_1, routes.BRU_COI_1,
        ]

        routes_b = [
            routes.FRI_LAU_2, routes.BER_FRI_2, routes.BER_LUC_2,
            routes.LUC_ZOU_2, routes.ZOU_ZUR_2, routes.OLT_ZUR_1,
            routes.BAL_OLT_1, routes.BAL_DE1_1, routes.BAL_DEL_1,
            routes.SCZ_ZOU_2, routes.SCZ_WAS_2, routes.BEL_WAS_2,
            routes.BEL_LUG_2, routes.PFA_SCZ_1, routes.PFA_SAR_1,
            routes.SAR_VAD_1, routes.AT2_VAD_1,
        ]

        longest_r = Trail.longest(routes_r)
        longest_g = Trail.longest(routes_g)
        longest_b = Trail.longest(routes_b)

        assert longest_r.length == 28
        assert longest_g.length == 21
        assert longest_b.length == 17

    def test_trail_longest_works_on_known_example_2(self):
        """Test longest trail on known example 2."""
        routes = ChRoutes()

        routes_r = [
            routes.BRI_LOC_1, routes.BRI_SIO_1, routes.MAR_SIO_1,
            routes.LAU_MAR_1, routes.GEN_LAU_1, routes.GEN_YVE_1,
            routes.LCF_YVE_1, routes.DEL_LCF_1, routes.DEL_SOL_1,
            routes.OLT_SOL_1, routes.BAL_OLT_1, routes.BER_LUC_1,
            routes.SCE_WIN_1,
        ]

        routes_g = [
            routes.DE2_SCE_1, routes.SCE_WIN_2, routes.WIN_ZUR_1,
            routes.ZOU_ZUR_1, routes.SCZ_ZOU_1, routes.SCZ_WAS_1,
            routes.BEL_WAS_1, routes.BEL_LUG_1, routes.COI_WAS_1,
            routes.COI_SAR_1, routes.SAR_VAD_1, routes.AT2_VAD_1,
            routes.BRU_COI_1, routes.BRU_IT2_1,
        ]

        routes_b = [
            routes.DE4_KRE_1, routes.KRE_WIN_1, routes.WIN_ZUR_2,
            routes.BAD_ZUR_1, routes.ZOU_ZUR_2, routes.LUC_ZOU_2,
            routes.INT_LUC_1, routes.BRI_INT_1, routes.BER_INT_1,
            routes.BER_FRI_1, routes.BER_NEU_1, routes.LCF_NEU_1,
            routes.FR3_LCF_1, routes.BER_SOL_1, routes.BAL_DEL_1,
            routes.BAL_DE1_1,
        ]

        longest_r = Trail.longest(routes_r)
        longest_g = Trail.longest(routes_g)
        longest_b = Trail.longest(routes_b)

        assert longest_r.length == 35
        assert longest_g.length == 19
        assert longest_b.length == 18

    def test_trail_longest_works_on_known_example_4(self):
        """Test longest trail on known example 4."""
        routes = ChRoutes()

        routes_r = [
            routes.FRI_LAU_1, routes.BER_FRI_1, routes.BER_LUC_1,
            routes.BER_INT_1, routes.INT_LUC_1, routes.LUC_ZOU_1,
            routes.ZOU_ZUR_1, routes.STG_ZUR_1, routes.DE5_STG_1,
            routes.AT1_STG_1, routes.LUC_SCZ_1, routes.SCZ_WAS_1,
            routes.BEL_WAS_1, routes.BEL_LOC_1, routes.IT4_LOC_1,
            routes.IT3_LUG_1,
        ]

        routes_g = [
            routes.SCE_WIN_1, routes.WIN_ZUR_1, routes.OLT_ZUR_1,
            routes.LUC_OLT_1, routes.STG_WIN_1, routes.STG_VAD_1,
            routes.SAR_VAD_1, routes.COI_SAR_1, routes.BRU_COI_1,
            routes.COI_WAS_1, routes.BRI_WAS_1, routes.BRI_INT_1,
            routes.BRI_LOC_1, routes.LOC_LUG_1, routes.BEL_LUG_1,
        ]

        longest_r = Trail.longest(routes_r)
        longest_g = Trail.longest(routes_g)

        assert longest_r.length == 31
        assert longest_g.length == 31

    def test_trail_longest_works_on_known_example_5(self):
        """Test longest trail on known example 5."""
        routes = ChRoutes()

        routes_r = [
            routes.DE2_SCE_1, routes.SCE_WIN_1, routes.SCE_ZUR_1,
            routes.ZOU_ZUR_1, routes.LUC_ZOU_1, routes.LUC_OLT_1,
            routes.BAL_OLT_1, routes.OLT_SOL_1, routes.BER_SOL_1,
            routes.SCZ_ZOU_1, routes.SCZ_WAS_1, routes.BRI_WAS_1,
            routes.COI_WAS_1, routes.COI_SAR_1, routes.SAR_VAD_1,
            routes.BRU_COI_1, routes.BRU_IT2_1,
        ]

        routes_g = [
            routes.BAL_DE1_1, routes.BAL_DEL_1, routes.DEL_LCF_1,
            routes.FR3_LCF_1, routes.LCF_YVE_1, routes.GEN_YVE_1,
            routes.LCF_NEU_1, routes.BER_NEU_1, routes.BER_FRI_1,
            routes.BER_LUC_1, routes.LUC_SCZ_1, routes.PFA_SCZ_1,
            routes.PFA_ZUR_1, routes.WIN_ZUR_1, routes.STG_ZUR_1,
            routes.KRE_STG_1, routes.AT1_STG_1, routes.AT2_VAD_1,
        ]

        longest_r = Trail.longest(routes_r)
        longest_g = Trail.longest(routes_g)

        assert longest_r.length == 22
        assert longest_g.length == 28
