"""Tests for the GameState class - ported from Java GameStateTest.java"""

import pytest
import random
from tchu.game.game_state import GameState
from tchu.game.player_id import PlayerId
from tchu.game.station import Station
from tchu.game.route import Route, Level
from tchu.game.color import Color
from tchu.game.card import Card
from tchu.game.ticket import Ticket
from tchu.game.trip import Trip
from tchu.game.sorted_bag import SortedBag


RANDOM_ITERATIONS = 100
RANDOM_SEED = 2021

# Initial deck size: (8 * 12 + 14) - 5 - 2 * 4 = 110 - 5 - 8 = 97
INITIAL_CARD_DECK_SIZE = (8 * 12 + 14) - 5 - 2 * 4


def all_cards() -> SortedBag:
    """Create a sorted bag with all game cards (14 locomotives + 12 of each color)."""
    cards_builder = {}
    cards_builder[Card.LOCOMOTIVE] = 14
    for card in Card.CARS:
        cards_builder[card] = 12
    return SortedBag(cards_builder)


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


class TestGameState:
    """Tests for the GameState class."""

    def test_game_state_initial_creates_correct_initial_state(self):
        """Test that initial() creates correct initial state."""
        ch_map = ChMap()
        all_cards_bag = all_cards()
        all_tickets = SortedBag.of_list(ch_map.ALL_TICKETS)

        rng = random.Random(RANDOM_SEED)
        for _ in range(10):
            game_state = GameState.initial(all_tickets, rng)

            # Collect all cards in game
            all_game_cards_builder = {}
            for slot in range(5):
                card = game_state.card_state.face_up_card(slot)
                all_game_cards_builder[card] = all_game_cards_builder.get(card, 0) + 1

            gs = game_state
            while not gs.card_state.is_deck_empty:
                card = gs.top_card()
                all_game_cards_builder[card] = all_game_cards_builder.get(card, 0) + 1
                gs = gs.without_top_card()

            for player_id in [PlayerId.PLAYER_1, PlayerId.PLAYER_2]:
                for card in game_state.player_state_full(player_id).cards():
                    all_game_cards_builder[card] = all_game_cards_builder.get(card, 0) + 1

            all_game_cards = SortedBag(all_game_cards_builder)
            assert all_game_cards == all_cards_bag

            assert game_state.top_tickets(len(all_tickets)) == all_tickets
            assert game_state.card_state.deck_size == INITIAL_CARD_DECK_SIZE
            assert game_state.card_state.discards_size == 0
            assert game_state.claimed_routes() == []
            assert game_state.last_player is None
            assert game_state.current_player_id is not None

            for player_id in [PlayerId.PLAYER_1, PlayerId.PLAYER_2]:
                player_state = game_state.player_state_full(player_id)
                assert list(player_state.routes) == []
                assert player_state.tickets() == SortedBag()
                assert player_state.ticket_count == 0
                assert player_state.card_count == 4
                assert player_state.car_count() == 40
                assert player_state.claim_points() == 0

    def test_game_state_initial_chooses_first_player_randomly(self):
        """Test that initial() chooses first player randomly."""
        ch_map = ChMap()
        all_tickets = SortedBag.of_list(ch_map.ALL_TICKETS)

        rng = random.Random(RANDOM_SEED)
        first_players = set()
        for _ in range(100):
            game_state = GameState.initial(all_tickets, rng)
            first_players.add(game_state.current_player_id)

        assert first_players == {PlayerId.PLAYER_1, PlayerId.PLAYER_2}

    def test_game_state_initial_shuffles_tickets(self):
        """Test that initial() shuffles tickets differently each time."""
        ch_map = ChMap()
        all_tickets = SortedBag.of_list(ch_map.ALL_TICKETS)
        tickets_permutations = set()
        iterations = 10

        rng = random.Random(RANDOM_SEED)
        for _ in range(iterations):
            game_state = GameState.initial(all_tickets, rng)

            # Extract tickets in order
            tickets = []
            prev_top_tickets = SortedBag()
            for j in range(len(all_tickets) + 1):
                top_tickets = game_state.top_tickets(j)
                new_tickets = top_tickets.difference(prev_top_tickets)
                tickets.extend(list(new_tickets))
                prev_top_tickets = top_tickets

            tickets_permutations.add(tuple(tickets))

        assert len(tickets_permutations) == iterations

    def test_game_state_current_player_state_returns_current_player_state(self):
        """Test that current_player_state_full returns current player's state."""
        ch_map = ChMap()
        all_tickets = SortedBag.of_list(ch_map.ALL_TICKETS)

        rng = random.Random(RANDOM_SEED)
        for _ in range(100):
            game_state = GameState.initial(all_tickets, rng)
            current_player = game_state.current_player_id
            assert game_state.player_state_full(current_player) == game_state.current_player_state_full()

    def test_game_state_top_tickets_fails_with_incorrect_number_of_tickets(self):
        """Test that top_tickets fails with invalid count."""
        ch_map = ChMap()
        all_tickets = SortedBag.of_list(ch_map.ALL_TICKETS)
        tickets_count = len(all_tickets)
        game_state = GameState.initial(all_tickets, random.Random(RANDOM_SEED))

        for c in [-1, tickets_count + 1, tickets_count + 2, tickets_count + 3]:
            with pytest.raises(ValueError):
                game_state.top_tickets(c)

    def test_game_state_without_top_tickets_fails_with_incorrect_number_of_tickets(self):
        """Test that without_top_tickets fails with invalid count."""
        ch_map = ChMap()
        all_tickets = SortedBag.of_list(ch_map.ALL_TICKETS)
        tickets_count = len(all_tickets)
        game_state = GameState.initial(all_tickets, random.Random(RANDOM_SEED))

        for c in [-1, tickets_count + 1, tickets_count + 2, tickets_count + 3]:
            with pytest.raises(ValueError):
                game_state.without_top_tickets(c)

    def test_game_state_without_top_tickets_removes_top_tickets(self):
        """Test that without_top_tickets removes the top tickets."""
        ch_map = ChMap()
        all_tickets = list(ch_map.ALL_TICKETS)

        rng = random.Random(RANDOM_SEED)
        for i in range(6):
            rng.shuffle(all_tickets)
            sub_tickets = SortedBag.of_list(all_tickets[:32])
            game_state = GameState.initial(sub_tickets, rng)

            batch_size = 1 << i  # 1, 2, 4, 8, 16, 32
            tickets_builder = {}
            j = 0
            while j + batch_size <= 32:
                top = game_state.top_tickets(batch_size)
                for ticket in top:
                    tickets_builder[ticket] = tickets_builder.get(ticket, 0) + 1
                game_state = game_state.without_top_tickets(batch_size)
                j += batch_size

            assert SortedBag(tickets_builder) == sub_tickets

    def test_game_state_top_card_fails_when_deck_is_empty(self):
        """Test that top_card fails when deck is empty."""
        game_state = GameState.initial(SortedBag(), random.Random(RANDOM_SEED))
        for _ in range(INITIAL_CARD_DECK_SIZE):
            game_state = game_state.without_top_card()
        # Now deck is empty
        with pytest.raises((ValueError, IndexError)):
            game_state.top_card()

    def test_game_state_without_top_card_fails_when_deck_is_empty(self):
        """Test that without_top_card fails when deck is empty."""
        game_state = GameState.initial(SortedBag(), random.Random(RANDOM_SEED))
        for _ in range(INITIAL_CARD_DECK_SIZE):
            game_state = game_state.without_top_card()
        # Now deck is empty
        with pytest.raises((ValueError, IndexError)):
            game_state.without_top_card()

    def test_game_state_with_more_discarded_cards_works(self):
        """Test that with_more_discarded_cards correctly accumulates discards."""
        game_state = GameState.initial(SortedBag(), random.Random(RANDOM_SEED))
        assert game_state.card_state.discards_size == 0

        game_state = game_state.with_more_discarded_cards(SortedBag.of(Card.RED))
        assert game_state.card_state.discards_size == 1

        game_state = game_state.with_more_discarded_cards(SortedBag.of_count(2, Card.BLUE))
        assert game_state.card_state.discards_size == 3

        game_state = game_state.with_more_discarded_cards(SortedBag.of_count(4, Card.WHITE))
        assert game_state.card_state.discards_size == 7

        game_state = game_state.with_more_discarded_cards(SortedBag.of_count(8, Card.LOCOMOTIVE))
        assert game_state.card_state.discards_size == 15

    def test_game_state_with_card_deck_recreated_if_needed_works(self):
        """Test that with_cards_deck_recreated_if_needed works correctly."""
        rng = random.Random(RANDOM_SEED)
        game_state = GameState.initial(SortedBag(), rng)

        # Draw all cards from deck, moving them to discards
        for _ in range(INITIAL_CARD_DECK_SIZE):
            top_card = game_state.top_card()
            game_state = game_state.with_cards_deck_recreated_if_needed(rng)  # deck not empty, no-op
            game_state = game_state.without_top_card()
            game_state = game_state.with_more_discarded_cards(SortedBag.of(top_card))

        assert game_state.card_state.is_deck_empty
        assert game_state.card_state.discards_size == INITIAL_CARD_DECK_SIZE

        # Recreate deck from discards
        game_state = game_state.with_cards_deck_recreated_if_needed(rng)
        assert game_state.card_state.deck_size == INITIAL_CARD_DECK_SIZE
        assert game_state.card_state.discards_size == 0

        # Verify all cards are still there
        all_game_cards_builder = {}
        for slot in range(5):
            card = game_state.card_state.face_up_card(slot)
            all_game_cards_builder[card] = all_game_cards_builder.get(card, 0) + 1

        gs = game_state
        while not gs.card_state.is_deck_empty:
            card = gs.top_card()
            all_game_cards_builder[card] = all_game_cards_builder.get(card, 0) + 1
            gs = gs.without_top_card()

        for player_id in [PlayerId.PLAYER_1, PlayerId.PLAYER_2]:
            for card in game_state.player_state_full(player_id).cards():
                all_game_cards_builder[card] = all_game_cards_builder.get(card, 0) + 1

        assert SortedBag(all_game_cards_builder) == all_cards()

    def test_game_state_with_initially_chosen_tickets_works(self):
        """Test that with_initially_chosen_tickets works correctly."""
        ch_map = ChMap()
        tickets = ch_map.ALL_TICKETS
        tickets1 = SortedBag.of_list(tickets[:5])
        tickets2 = SortedBag.of_list(tickets[5:10])
        tickets_bag = SortedBag.of_list(tickets[10:])
        game_state = GameState.initial(tickets_bag, random.Random(RANDOM_SEED))

        game_state = game_state.with_initially_chosen_tickets(PlayerId.PLAYER_1, tickets1)
        game_state = game_state.with_initially_chosen_tickets(PlayerId.PLAYER_2, tickets2)

        assert game_state.player_state_full(PlayerId.PLAYER_1).tickets() == tickets1
        assert game_state.player_state_full(PlayerId.PLAYER_2).tickets() == tickets2
        assert game_state.top_tickets(game_state.tickets_count) == tickets_bag

    def test_game_state_for_next_turn_works(self):
        """Test that for_next_turn correctly advances the turn."""
        game_state = GameState.initial(SortedBag(), random.Random(RANDOM_SEED))
        initial_player = game_state.current_player_id
        next_player = initial_player.next()

        # After for_next_turn, the current player should be the other player
        game_state = game_state.for_next_turn()
        assert game_state.current_player_id == next_player

        # And going again brings us back
        game_state = game_state.for_next_turn()
        assert game_state.current_player_id == initial_player
