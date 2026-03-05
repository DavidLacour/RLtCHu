"""Tests for the PublicGameState class - ported from Java PublicGameStateTest.java"""

import pytest
import random
from tchu.game.public_game_state import PublicGameState
from tchu.game.public_card_state import PublicCardState
from tchu.game.public_player_state import PublicPlayerState
from tchu.game.player_state import PlayerState
from tchu.game.player_id import PlayerId
from tchu.game.station import Station
from tchu.game.route import Route, Level
from tchu.game.color import Color
from tchu.game.card import Card
from tchu.game.sorted_bag import SortedBag


RANDOM_ITERATIONS = 100
RANDOM_SEED = 2021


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

        # Routes
        self.ALL_ROUTES = [
            Route("AT1_STG_1", self.AT1, self.STG, 4, Level.UNDERGROUND, None),
            Route("AT2_VAD_1", self.AT2, self.VAD, 1, Level.UNDERGROUND, Color.RED),
            Route("BAD_BAL_1", self.BAD, self.BAL, 3, Level.UNDERGROUND, Color.RED),
            Route("BAD_OLT_1", self.BAD, self.OLT, 2, Level.OVERGROUND, Color.VIOLET),
            Route("BAD_ZUR_1", self.BAD, self.ZUR, 1, Level.OVERGROUND, Color.YELLOW),
            Route("BAL_DE1_1", self.BAL, self.DE1, 1, Level.UNDERGROUND, Color.BLUE),
            Route("BAL_DEL_1", self.BAL, self.DEL, 2, Level.UNDERGROUND, Color.YELLOW),
            Route("BAL_OLT_1", self.BAL, self.OLT, 2, Level.UNDERGROUND, Color.ORANGE),
            Route("BEL_LOC_1", self.BEL, self.LOC, 1, Level.UNDERGROUND, Color.BLACK),
            Route("BEL_LUG_1", self.BEL, self.LUG, 1, Level.UNDERGROUND, Color.RED),
            Route("BEL_LUG_2", self.BEL, self.LUG, 1, Level.UNDERGROUND, Color.YELLOW),
            Route("BEL_WAS_1", self.BEL, self.WAS, 4, Level.UNDERGROUND, None),
            Route("BEL_WAS_2", self.BEL, self.WAS, 4, Level.UNDERGROUND, None),
            Route("BER_FRI_1", self.BER, self.FRI, 1, Level.OVERGROUND, Color.ORANGE),
            Route("BER_FRI_2", self.BER, self.FRI, 1, Level.OVERGROUND, Color.YELLOW),
            Route("BER_INT_1", self.BER, self.INT, 3, Level.OVERGROUND, Color.BLUE),
            Route("BER_LUC_1", self.BER, self.LUC, 4, Level.OVERGROUND, None),
            Route("BER_LUC_2", self.BER, self.LUC, 4, Level.OVERGROUND, None),
            Route("BER_NEU_1", self.BER, self.NEU, 2, Level.OVERGROUND, Color.RED),
            Route("BER_SOL_1", self.BER, self.SOL, 2, Level.OVERGROUND, Color.BLACK),
            Route("BRI_INT_1", self.BRI, self.INT, 2, Level.UNDERGROUND, Color.WHITE),
            Route("BRI_IT5_1", self.BRI, self.IT5, 3, Level.UNDERGROUND, Color.GREEN),
            Route("BRI_LOC_1", self.BRI, self.LOC, 6, Level.UNDERGROUND, None),
            Route("BRI_SIO_1", self.BRI, self.SIO, 3, Level.UNDERGROUND, Color.BLACK),
            Route("BRI_WAS_1", self.BRI, self.WAS, 4, Level.UNDERGROUND, Color.RED),
            Route("BRU_COI_1", self.BRU, self.COI, 5, Level.UNDERGROUND, None),
            Route("BRU_DAV_1", self.BRU, self.DAV, 4, Level.UNDERGROUND, Color.BLUE),
            Route("BRU_IT2_1", self.BRU, self.IT2, 2, Level.UNDERGROUND, Color.GREEN),
            Route("COI_DAV_1", self.COI, self.DAV, 2, Level.UNDERGROUND, Color.VIOLET),
            Route("COI_SAR_1", self.COI, self.SAR, 1, Level.UNDERGROUND, Color.WHITE),
            Route("COI_WAS_1", self.COI, self.WAS, 5, Level.UNDERGROUND, None),
            Route("DAV_AT3_1", self.DAV, self.AT3, 3, Level.UNDERGROUND, None),
            Route("DAV_IT1_1", self.DAV, self.IT1, 3, Level.UNDERGROUND, None),
            Route("DAV_SAR_1", self.DAV, self.SAR, 3, Level.UNDERGROUND, Color.BLACK),
            Route("DE2_SCE_1", self.DE2, self.SCE, 1, Level.OVERGROUND, Color.YELLOW),
            Route("DE3_KRE_1", self.DE3, self.KRE, 1, Level.OVERGROUND, Color.ORANGE),
            Route("DE4_KRE_1", self.DE4, self.KRE, 1, Level.OVERGROUND, Color.WHITE),
            Route("DE5_STG_1", self.DE5, self.STG, 2, Level.OVERGROUND, None),
            Route("DEL_FR4_1", self.DEL, self.FR4, 2, Level.UNDERGROUND, Color.BLACK),
            Route("DEL_LCF_1", self.DEL, self.LCF, 3, Level.UNDERGROUND, Color.WHITE),
            Route("DEL_SOL_1", self.DEL, self.SOL, 1, Level.UNDERGROUND, Color.VIOLET),
            Route("FR1_MAR_1", self.FR1, self.MAR, 2, Level.UNDERGROUND, None),
            Route("FR2_GEN_1", self.FR2, self.GEN, 1, Level.OVERGROUND, Color.YELLOW),
            Route("FR3_LCF_1", self.FR3, self.LCF, 2, Level.UNDERGROUND, Color.GREEN),
            Route("FRI_LAU_1", self.FRI, self.LAU, 3, Level.OVERGROUND, Color.RED),
            Route("FRI_LAU_2", self.FRI, self.LAU, 3, Level.OVERGROUND, Color.VIOLET),
            Route("GEN_LAU_1", self.GEN, self.LAU, 4, Level.OVERGROUND, Color.BLUE),
            Route("GEN_LAU_2", self.GEN, self.LAU, 4, Level.OVERGROUND, Color.WHITE),
            Route("GEN_YVE_1", self.GEN, self.YVE, 6, Level.OVERGROUND, None),
            Route("INT_LUC_1", self.INT, self.LUC, 4, Level.OVERGROUND, Color.VIOLET),
            Route("IT3_LUG_1", self.IT3, self.LUG, 2, Level.UNDERGROUND, Color.WHITE),
            Route("IT4_LOC_1", self.IT4, self.LOC, 2, Level.UNDERGROUND, Color.ORANGE),
            Route("KRE_SCE_1", self.KRE, self.SCE, 3, Level.OVERGROUND, Color.VIOLET),
            Route("KRE_STG_1", self.KRE, self.STG, 1, Level.OVERGROUND, Color.GREEN),
            Route("KRE_WIN_1", self.KRE, self.WIN, 2, Level.OVERGROUND, Color.YELLOW),
            Route("LAU_MAR_1", self.LAU, self.MAR, 4, Level.UNDERGROUND, Color.ORANGE),
            Route("LAU_NEU_1", self.LAU, self.NEU, 4, Level.OVERGROUND, None),
            Route("LCF_NEU_1", self.LCF, self.NEU, 1, Level.UNDERGROUND, Color.ORANGE),
            Route("LCF_YVE_1", self.LCF, self.YVE, 3, Level.UNDERGROUND, Color.YELLOW),
            Route("LOC_LUG_1", self.LOC, self.LUG, 1, Level.UNDERGROUND, Color.VIOLET),
            Route("LUC_OLT_1", self.LUC, self.OLT, 3, Level.OVERGROUND, Color.GREEN),
            Route("LUC_SCZ_1", self.LUC, self.SCZ, 1, Level.OVERGROUND, Color.BLUE),
            Route("LUC_ZOU_1", self.LUC, self.ZOU, 1, Level.OVERGROUND, Color.ORANGE),
            Route("LUC_ZOU_2", self.LUC, self.ZOU, 1, Level.OVERGROUND, Color.YELLOW),
            Route("MAR_SIO_1", self.MAR, self.SIO, 2, Level.UNDERGROUND, Color.GREEN),
            Route("NEU_SOL_1", self.NEU, self.SOL, 4, Level.OVERGROUND, Color.GREEN),
            Route("NEU_YVE_1", self.NEU, self.YVE, 2, Level.OVERGROUND, Color.BLACK),
            Route("OLT_SOL_1", self.OLT, self.SOL, 1, Level.OVERGROUND, Color.BLUE),
            Route("OLT_ZUR_1", self.OLT, self.ZUR, 3, Level.OVERGROUND, Color.WHITE),
            Route("PFA_SAR_1", self.PFA, self.SAR, 3, Level.UNDERGROUND, Color.YELLOW),
            Route("PFA_SCZ_1", self.PFA, self.SCZ, 1, Level.OVERGROUND, Color.VIOLET),
            Route("PFA_STG_1", self.PFA, self.STG, 3, Level.OVERGROUND, Color.ORANGE),
            Route("PFA_ZUR_1", self.PFA, self.ZUR, 2, Level.OVERGROUND, Color.BLUE),
            Route("SAR_VAD_1", self.SAR, self.VAD, 1, Level.UNDERGROUND, Color.ORANGE),
            Route("SCE_WIN_1", self.SCE, self.WIN, 1, Level.OVERGROUND, Color.BLACK),
            Route("SCE_WIN_2", self.SCE, self.WIN, 1, Level.OVERGROUND, Color.WHITE),
            Route("SCE_ZUR_1", self.SCE, self.ZUR, 3, Level.OVERGROUND, Color.ORANGE),
            Route("SCZ_WAS_1", self.SCZ, self.WAS, 2, Level.UNDERGROUND, Color.GREEN),
            Route("SCZ_WAS_2", self.SCZ, self.WAS, 2, Level.UNDERGROUND, Color.YELLOW),
            Route("SCZ_ZOU_1", self.SCZ, self.ZOU, 1, Level.OVERGROUND, Color.BLACK),
            Route("SCZ_ZOU_2", self.SCZ, self.ZOU, 1, Level.OVERGROUND, Color.WHITE),
            Route("STG_VAD_1", self.STG, self.VAD, 2, Level.UNDERGROUND, Color.BLUE),
            Route("STG_WIN_1", self.STG, self.WIN, 3, Level.OVERGROUND, Color.RED),
            Route("STG_ZUR_1", self.STG, self.ZUR, 4, Level.OVERGROUND, Color.BLACK),
            Route("WIN_ZUR_1", self.WIN, self.ZUR, 1, Level.OVERGROUND, Color.BLUE),
            Route("WIN_ZUR_2", self.WIN, self.ZUR, 1, Level.OVERGROUND, Color.VIOLET),
            Route("ZOU_ZUR_1", self.ZOU, self.ZUR, 1, Level.OVERGROUND, Color.GREEN),
            Route("ZOU_ZUR_2", self.ZOU, self.ZUR, 1, Level.OVERGROUND, Color.RED),
        ]


def initial_player_state() -> PublicPlayerState:
    """Create an initial player state (casting from PlayerState)."""
    ps = PlayerState.initial(SortedBag.of_count(4, Card.RED))
    return PublicPlayerState(ps.ticket_count, ps.card_count, ps.routes)


class TestPublicGameState:
    """Tests for the PublicGameState class."""

    def test_public_game_state_constructor_fails_with_invalid_tickets_count(self):
        """Test that constructor fails with negative tickets count."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps = initial_player_state()
        player_states = (initial_ps, initial_ps)

        for i in range(-10, 0):
            with pytest.raises(ValueError):
                PublicGameState(
                    tickets_count=i,
                    card_state=card_state,
                    current_player_id=PlayerId.PLAYER_1,
                    player_states=player_states,
                    last_player=PlayerId.PLAYER_1,
                )

    def test_public_game_state_constructor_fails_with_invalid_player_state(self):
        """Test that constructor fails with wrong number of player states."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps = initial_player_state()

        with pytest.raises(ValueError):
            PublicGameState(
                tickets_count=1,
                card_state=card_state,
                current_player_id=PlayerId.PLAYER_1,
                player_states=(initial_ps,),  # Only one player state
                last_player=PlayerId.PLAYER_1,
            )

    def test_public_game_state_tickets_count_returns_tickets_count(self):
        """Test that tickets_count returns the tickets count."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps = initial_player_state()
        player_states = (initial_ps, initial_ps)

        for tickets_count in range(10):
            pgs = PublicGameState(
                tickets_count=tickets_count,
                card_state=card_state,
                current_player_id=PlayerId.PLAYER_1,
                player_states=player_states,
                last_player=PlayerId.PLAYER_1,
            )
            assert pgs.tickets_count == tickets_count

    def test_public_game_state_can_draw_tickets_works(self):
        """Test that can_draw_tickets works correctly."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps = initial_player_state()
        player_states = (initial_ps, initial_ps)

        for tickets_count in range(10):
            pgs = PublicGameState(
                tickets_count=tickets_count,
                card_state=card_state,
                current_player_id=PlayerId.PLAYER_1,
                player_states=player_states,
                last_player=PlayerId.PLAYER_1,
            )
            # Can draw tickets if count >= 3 (IN_GAME_TICKETS_COUNT)
            can_draw = tickets_count >= 3
            assert pgs.can_draw_tickets() == can_draw

    def test_public_game_state_card_state_returns_card_state(self):
        """Test that card_state returns the card state."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps = initial_player_state()
        player_states = (initial_ps, initial_ps)

        pgs = PublicGameState(
            tickets_count=1,
            card_state=card_state,
            current_player_id=PlayerId.PLAYER_1,
            player_states=player_states,
            last_player=PlayerId.PLAYER_1,
        )
        assert pgs.card_state == card_state

    def test_public_game_state_can_draw_cards_works(self):
        """Test that can_draw_cards works correctly."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        initial_ps = initial_player_state()
        player_states = (initial_ps, initial_ps)

        for total_cards in range(10):
            can_draw = total_cards >= 5
            for deck_size in range(total_cards + 1):
                discards_size = total_cards - deck_size
                card_state = PublicCardState(tuple(face_up_cards), deck_size, discards_size)
                pgs = PublicGameState(
                    tickets_count=1,
                    card_state=card_state,
                    current_player_id=PlayerId.PLAYER_1,
                    player_states=player_states,
                    last_player=PlayerId.PLAYER_1,
                )
                assert pgs.can_draw_cards() == can_draw

    def test_public_game_state_current_player_id_returns_current_player_id(self):
        """Test that current_player_id returns the current player ID."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps = initial_player_state()
        player_states = (initial_ps, initial_ps)

        for player_id in [PlayerId.PLAYER_1, PlayerId.PLAYER_2]:
            pgs = PublicGameState(
                tickets_count=1,
                card_state=card_state,
                current_player_id=player_id,
                player_states=player_states,
                last_player=PlayerId.PLAYER_1,
            )
            assert pgs.current_player_id == player_id

    def test_public_game_state_player_state_returns_player_state(self):
        """Test that player_state returns the correct player state."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps1 = PublicPlayerState(0, 4, ())
        initial_ps2 = PublicPlayerState(1, 5, ())
        player_states = (initial_ps1, initial_ps2)

        pgs = PublicGameState(
            tickets_count=1,
            card_state=card_state,
            current_player_id=PlayerId.PLAYER_1,
            player_states=player_states,
            last_player=PlayerId.PLAYER_1,
        )
        assert pgs.player_state(PlayerId.PLAYER_1) == initial_ps1
        assert pgs.player_state(PlayerId.PLAYER_2) == initial_ps2

    def test_public_game_state_current_player_state_returns_current_player_state(self):
        """Test that current_player_state returns the current player's state."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps1 = PublicPlayerState(0, 4, ())
        initial_ps2 = PublicPlayerState(1, 5, ())
        player_states = (initial_ps1, initial_ps2)

        pgs1 = PublicGameState(
            tickets_count=1,
            card_state=card_state,
            current_player_id=PlayerId.PLAYER_1,
            player_states=player_states,
            last_player=PlayerId.PLAYER_1,
        )
        assert pgs1.current_player_state() == initial_ps1

        pgs2 = PublicGameState(
            tickets_count=1,
            card_state=card_state,
            current_player_id=PlayerId.PLAYER_2,
            player_states=player_states,
            last_player=PlayerId.PLAYER_1,
        )
        assert pgs2.current_player_state() == initial_ps2

    def test_public_game_state_claimed_routes_returns_claimed_routes(self):
        """Test that claimed_routes returns all routes claimed by both players."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        ch_map = ChMap()
        routes = list(ch_map.ALL_ROUTES)
        max_routes_per_player = len(routes) // 2

        rng = random.Random(RANDOM_SEED)
        for _ in range(RANDOM_ITERATIONS):
            rng.shuffle(routes)
            n1 = rng.randint(0, max_routes_per_player - 1)
            n2 = rng.randint(0, max_routes_per_player - 1)

            routes1 = routes[:n1]
            routes2 = routes[n1:n1 + n2]
            routes12 = set(routes1 + routes2)

            ps1 = PublicPlayerState(0, 0, tuple(routes1))
            ps2 = PublicPlayerState(0, 0, tuple(routes2))
            player_states = (ps1, ps2)

            pgs = PublicGameState(
                tickets_count=1,
                card_state=card_state,
                current_player_id=PlayerId.PLAYER_1,
                player_states=player_states,
                last_player=PlayerId.PLAYER_1,
            )
            assert set(pgs.claimed_routes()) == routes12

    def test_public_game_state_last_player_returns_last_player(self):
        """Test that last_player returns the last player."""
        face_up_cards = [Card.LOCOMOTIVE] * 5
        card_state = PublicCardState(tuple(face_up_cards), 0, 0)
        initial_ps = initial_player_state()
        player_states = (initial_ps, initial_ps)

        pgs1 = PublicGameState(
            tickets_count=1,
            card_state=card_state,
            current_player_id=PlayerId.PLAYER_1,
            player_states=player_states,
            last_player=PlayerId.PLAYER_1,
        )
        assert pgs1.last_player == PlayerId.PLAYER_1

        pgs2 = PublicGameState(
            tickets_count=1,
            card_state=card_state,
            current_player_id=PlayerId.PLAYER_1,
            player_states=player_states,
            last_player=PlayerId.PLAYER_2,
        )
        assert pgs2.last_player == PlayerId.PLAYER_2

        pgsN = PublicGameState(
            tickets_count=1,
            card_state=card_state,
            current_player_id=PlayerId.PLAYER_1,
            player_states=player_states,
            last_player=None,
        )
        assert pgsN.last_player is None
