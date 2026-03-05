"""Tests for the Game class - ported from Java GameTest.java"""

import pytest
import random
from collections import deque
from enum import Enum, auto
from typing import Dict, List

from tchu.game.game import Game
from tchu.game.player import Player, TurnKind
from tchu.game.player_id import PlayerId
from tchu.game.public_game_state import PublicGameState
from tchu.game.player_state import PlayerState
from tchu.game.station import Station
from tchu.game.route import Route, Level
from tchu.game.color import Color
from tchu.game.card import Card
from tchu.game.ticket import Ticket
from tchu.game.trip import Trip
from tchu.game.sorted_bag import SortedBag


class PlayerMethod(Enum):
    """Enumeration of player methods for tracking calls."""
    INIT_PLAYERS = auto()
    RECEIVE_INFO = auto()
    UPDATE_STATE = auto()
    SET_INITIAL_TICKET_CHOICE = auto()
    CHOOSE_INITIAL_TICKETS = auto()
    NEXT_TURN = auto()
    CHOOSE_TICKETS = auto()
    DRAW_SLOT = auto()
    CLAIMED_ROUTE = auto()
    INITIAL_CLAIM_CARDS = auto()
    CHOOSE_ADDITIONAL_CARDS = auto()


class ChMap:
    """Swiss map for testing."""

    # Stations - cities
    BAD = Station(0, "Baden")
    BAL = Station(1, "Bale")
    BEL = Station(2, "Bellinzone")
    BER = Station(3, "Berne")
    BRI = Station(4, "Brigue")
    BRU = Station(5, "Brusio")
    COI = Station(6, "Coire")
    DAV = Station(7, "Davos")
    DEL = Station(8, "Delemont")
    FRI = Station(9, "Fribourg")
    GEN = Station(10, "Geneve")
    INT = Station(11, "Interlaken")
    KRE = Station(12, "Kreuzlingen")
    LAU = Station(13, "Lausanne")
    LCF = Station(14, "La Chaux-de-Fonds")
    LOC = Station(15, "Locarno")
    LUC = Station(16, "Lucerne")
    LUG = Station(17, "Lugano")
    MAR = Station(18, "Martigny")
    NEU = Station(19, "Neuchatel")
    OLT = Station(20, "Olten")
    PFA = Station(21, "Pfaffikon")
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
    ZUR = Station(33, "Zurich")

    # Stations - countries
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

    DE = [DE1, DE2, DE3, DE4, DE5]
    AT = [AT1, AT2, AT3]
    IT = [IT1, IT2, IT3, IT4, IT5]
    FR = [FR1, FR2, FR3, FR4]

    # Routes (without double routes!)
    ALL_ROUTES = [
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
        Route("BEL_WAS_1", BEL, WAS, 4, Level.UNDERGROUND, None),
        Route("BER_FRI_1", BER, FRI, 1, Level.OVERGROUND, Color.ORANGE),
        Route("BER_INT_1", BER, INT, 3, Level.OVERGROUND, Color.BLUE),
        Route("BER_LUC_1", BER, LUC, 4, Level.OVERGROUND, None),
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
        Route("GEN_LAU_1", GEN, LAU, 4, Level.OVERGROUND, Color.BLUE),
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
        Route("SCE_ZUR_1", SCE, ZUR, 3, Level.OVERGROUND, Color.ORANGE),
        Route("SCZ_WAS_1", SCZ, WAS, 2, Level.UNDERGROUND, Color.GREEN),
        Route("SCZ_ZOU_1", SCZ, ZOU, 1, Level.OVERGROUND, Color.BLACK),
        Route("STG_VAD_1", STG, VAD, 2, Level.UNDERGROUND, Color.BLUE),
        Route("STG_WIN_1", STG, WIN, 3, Level.OVERGROUND, Color.RED),
        Route("STG_ZUR_1", STG, ZUR, 4, Level.OVERGROUND, Color.BLACK),
        Route("WIN_ZUR_1", WIN, ZUR, 1, Level.OVERGROUND, Color.BLUE),
        Route("ZOU_ZUR_1", ZOU, ZUR, 1, Level.OVERGROUND, Color.GREEN),
    ]

    # Tickets
    @staticmethod
    def _ticket_to_neighbors(from_stations, de, at, it, fr):
        trips = []
        if de != 0:
            trips.extend(Trip.all(from_stations, ChMap.DE, de))
        if at != 0:
            trips.extend(Trip.all(from_stations, ChMap.AT, at))
        if it != 0:
            trips.extend(Trip.all(from_stations, ChMap.IT, it))
        if fr != 0:
            trips.extend(Trip.all(from_stations, ChMap.FR, fr))
        return Ticket.create(trips)

    @staticmethod
    def all_tickets():
        de_to_neighbors = ChMap._ticket_to_neighbors(ChMap.DE, 0, 5, 13, 5)
        at_to_neighbors = ChMap._ticket_to_neighbors(ChMap.AT, 5, 0, 6, 14)
        it_to_neighbors = ChMap._ticket_to_neighbors(ChMap.IT, 13, 6, 0, 11)
        fr_to_neighbors = ChMap._ticket_to_neighbors(ChMap.FR, 5, 14, 11, 0)

        return [
            # City-to-city tickets
            Ticket.single(ChMap.BAL, ChMap.BER, 5),
            Ticket.single(ChMap.BAL, ChMap.BRI, 10),
            Ticket.single(ChMap.BAL, ChMap.STG, 8),
            Ticket.single(ChMap.BER, ChMap.COI, 10),
            Ticket.single(ChMap.BER, ChMap.LUG, 12),
            Ticket.single(ChMap.BER, ChMap.SCZ, 5),
            Ticket.single(ChMap.BER, ChMap.ZUR, 6),
            Ticket.single(ChMap.FRI, ChMap.LUC, 5),
            Ticket.single(ChMap.GEN, ChMap.BAL, 13),
            Ticket.single(ChMap.GEN, ChMap.BER, 8),
            Ticket.single(ChMap.GEN, ChMap.SIO, 10),
            Ticket.single(ChMap.GEN, ChMap.ZUR, 14),
            Ticket.single(ChMap.INT, ChMap.WIN, 7),
            Ticket.single(ChMap.KRE, ChMap.ZUR, 3),
            Ticket.single(ChMap.LAU, ChMap.INT, 7),
            Ticket.single(ChMap.LAU, ChMap.LUC, 8),
            Ticket.single(ChMap.LAU, ChMap.STG, 13),
            Ticket.single(ChMap.LCF, ChMap.BER, 3),
            Ticket.single(ChMap.LCF, ChMap.LUC, 7),
            Ticket.single(ChMap.LCF, ChMap.ZUR, 8),
            Ticket.single(ChMap.LUC, ChMap.VAD, 6),
            Ticket.single(ChMap.LUC, ChMap.ZUR, 2),
            Ticket.single(ChMap.LUG, ChMap.COI, 10),
            Ticket.single(ChMap.NEU, ChMap.WIN, 9),
            Ticket.single(ChMap.OLT, ChMap.SCE, 5),
            Ticket.single(ChMap.SCE, ChMap.MAR, 15),
            Ticket.single(ChMap.SCE, ChMap.STG, 4),
            Ticket.single(ChMap.SCE, ChMap.ZOU, 3),
            Ticket.single(ChMap.STG, ChMap.BRU, 9),
            Ticket.single(ChMap.WIN, ChMap.SCZ, 3),
            Ticket.single(ChMap.ZUR, ChMap.BAL, 4),
            Ticket.single(ChMap.ZUR, ChMap.BRU, 11),
            Ticket.single(ChMap.ZUR, ChMap.LUG, 9),
            Ticket.single(ChMap.ZUR, ChMap.VAD, 6),
            # City to country tickets
            ChMap._ticket_to_neighbors([ChMap.BER], 6, 11, 8, 5),
            ChMap._ticket_to_neighbors([ChMap.COI], 6, 3, 5, 12),
            ChMap._ticket_to_neighbors([ChMap.LUG], 12, 13, 2, 14),
            ChMap._ticket_to_neighbors([ChMap.ZUR], 3, 7, 11, 7),
            # Country to country tickets (two of each)
            de_to_neighbors, de_to_neighbors,
            at_to_neighbors, at_to_neighbors,
            it_to_neighbors, it_to_neighbors,
            fr_to_neighbors, fr_to_neighbors,
        ]


class TooManyCallsError(Exception):
    """Error raised when too many calls are made."""
    pass


class TestPlayer:
    """A test player that makes random decisions."""

    CALLS_LIMIT = 10000
    MIN_CARD_COUNT = 16
    DRAW_TICKETS_ODDS = 15
    ABANDON_TUNNEL_ODDS = 10
    DRAW_ALL_TICKETS_TURN = 30

    def __init__(self, random_seed: int, all_routes: List[Route]):
        self.rng = random.Random(random_seed)
        self.all_routes = list(all_routes)

        self.calls: deque = deque()
        self.all_turns: deque = deque()
        self.all_infos: deque = deque()
        self.all_game_states: deque = deque()
        self.all_own_states: deque = deque()
        self.all_tickets_seen: deque = deque()

        self.own_id: PlayerId = None
        self.player_names: Dict[PlayerId, str] = None

        self.route_to_claim: Route = None
        self.initial_claim_cards_: SortedBag = None

    def _register_call(self, key: PlayerMethod):
        self.calls.append(key)
        if len(self.calls) >= self.CALLS_LIMIT:
            raise TooManyCallsError()

    def call_summary(self) -> Dict[PlayerMethod, int]:
        summary = {}
        for c in self.calls:
            summary[c] = summary.get(c, 0) + 1
        return summary

    def game_state(self) -> PublicGameState:
        return self.all_game_states[-1] if self.all_game_states else None

    def own_state(self) -> PlayerState:
        return self.all_own_states[-1] if self.all_own_states else None

    def own_name(self) -> str:
        if self.own_id is None or self.player_names is None:
            return "<anonyme>"
        return self.player_names.get(self.own_id, "<anonyme>")

    def init_players(self, own_id: PlayerId, player_names: Dict[PlayerId, str]) -> None:
        self._register_call(PlayerMethod.INIT_PLAYERS)
        self.own_id = own_id
        self.player_names = dict(player_names)

    def receive_info(self, info: str) -> None:
        self._register_call(PlayerMethod.RECEIVE_INFO)
        self.all_infos.append(info)

    def update_state(self, new_state: PublicGameState, own_state: PlayerState) -> None:
        self._register_call(PlayerMethod.UPDATE_STATE)
        self.all_game_states.append(new_state)
        self.all_own_states.append(own_state)

    def set_initial_ticket_choice(self, tickets: SortedBag[Ticket]) -> None:
        self._register_call(PlayerMethod.SET_INITIAL_TICKET_CHOICE)
        self.all_tickets_seen.append(tickets)

    def choose_initial_tickets(self) -> SortedBag[Ticket]:
        self._register_call(PlayerMethod.CHOOSE_INITIAL_TICKETS)
        return self.all_tickets_seen[0] if self.all_tickets_seen else SortedBag()

    def next_turn(self) -> TurnKind:
        self._register_call(PlayerMethod.NEXT_TURN)
        turn = self._do_next_turn()
        self.all_turns.append(turn)
        return turn

    def _do_next_turn(self) -> TurnKind:
        game_state = self.game_state()
        if game_state.can_draw_tickets() and (
            len(self.all_turns) >= self.DRAW_ALL_TICKETS_TURN
            or self.rng.randint(0, self.DRAW_TICKETS_ODDS - 1) == 0
        ):
            return TurnKind.DRAW_TICKETS

        own_state = self.own_state()
        claimed_routes = set(game_state.claimed_routes())
        claimable_routes = [
            r for r in self.all_routes
            if r not in claimed_routes and own_state.can_claim_route(r)
        ]

        if not claimable_routes or own_state.card_count < self.MIN_CARD_COUNT:
            return TurnKind.DRAW_CARDS
        else:
            route = self.rng.choice(claimable_routes)
            for _ in range(3):
                if route.level == Level.OVERGROUND:
                    break
                # Slightly favor tunnels
                route = self.rng.choice(claimable_routes)

            cards = own_state.possible_claim_cards(route)
            self.route_to_claim = route
            self.initial_claim_cards_ = cards[0] if cards else None
            return TurnKind.CLAIM_ROUTE

    def choose_tickets(self, options: SortedBag[Ticket]) -> SortedBag[Ticket]:
        self._register_call(PlayerMethod.CHOOSE_TICKETS)
        self.all_tickets_seen.append(options)

        shuffled = list(options)
        self.rng.shuffle(shuffled)
        tickets_to_keep = 1 + self.rng.randint(0, len(options) - 1)
        return SortedBag.from_iterable(shuffled[:tickets_to_keep])

    def draw_slot(self) -> int:
        self._register_call(PlayerMethod.DRAW_SLOT)
        return self.rng.randint(-1, 4)  # -1 for deck, 0-4 for face-up

    def claimed_route(self) -> Route:
        self._register_call(PlayerMethod.CLAIMED_ROUTE)
        return self.route_to_claim

    def initial_claim_cards(self) -> SortedBag[Card]:
        self._register_call(PlayerMethod.INITIAL_CLAIM_CARDS)
        return self.initial_claim_cards_

    def choose_additional_cards(self, options: List[SortedBag[Card]]) -> SortedBag[Card]:
        self._register_call(PlayerMethod.CHOOSE_ADDITIONAL_CARDS)
        if self.rng.randint(0, self.ABANDON_TUNNEL_ODDS - 1) == 0:
            return SortedBag()
        return self.rng.choice(options) if options else SortedBag()


def play_random_game(random_seed: int) -> List[TestPlayer]:
    """Play a random game and return the test players."""
    rng = random.Random(random_seed)
    routes = ChMap.ALL_ROUTES
    tickets = ChMap.all_tickets()

    p1 = TestPlayer(rng.randint(0, 2**32 - 1), routes)
    p2 = TestPlayer(rng.randint(0, 2**32 - 1), routes)

    players = {
        PlayerId.PLAYER_1: p1,
        PlayerId.PLAYER_2: p2,
    }
    player_names = {
        PlayerId.PLAYER_1: "Ada",
        PlayerId.PLAYER_2: "Charles",
    }

    try:
        Game.play(players, player_names, SortedBag.from_iterable(tickets), rng)
    except TooManyCallsError:
        pass  # Game exceeded call limit

    return [p1, p2]


class TestGame:
    """Tests for the Game class."""

    def test_game_play_fails_with_not_enough_players(self):
        """Test that play fails with not enough players."""
        player_names = {PlayerId.PLAYER_1: "1", PlayerId.PLAYER_2: "2"}

        with pytest.raises(ValueError):
            Game.play({}, player_names, SortedBag(), random.Random(2021))

        with pytest.raises(ValueError):
            Game.play(
                {PlayerId.PLAYER_1: TestPlayer(0, [])},
                player_names,
                SortedBag(),
                random.Random(2021),
            )

    def test_game_play_fails_with_not_enough_player_names(self):
        """Test that play fails with not enough player names."""
        players = {
            PlayerId.PLAYER_1: TestPlayer(0, []),
            PlayerId.PLAYER_2: TestPlayer(0, []),
        }

        with pytest.raises(ValueError):
            Game.play(players, {}, SortedBag(), random.Random(2021))

        with pytest.raises(ValueError):
            Game.play(
                players,
                {PlayerId.PLAYER_1: "1"},
                SortedBag(),
                random.Random(2021),
            )

    def test_game_play_calls_init_players_exactly_once(self):
        """Test that play calls init_players exactly once per player."""
        unused_player_ids = set([PlayerId.PLAYER_1, PlayerId.PLAYER_2])
        player_names = None

        for player in play_random_game(2020):
            call_summary = player.call_summary()
            assert call_summary.get(PlayerMethod.INIT_PLAYERS, 0) == 1

            unused_player_ids.discard(player.own_id)
            if player_names is not None:
                assert player_names == player.player_names
            player_names = player.player_names

        assert len(unused_player_ids) == 0

    def test_game_play_calls_receive_info_often_enough(self):
        """Test that play calls receive_info frequently."""
        players = play_random_game(2021)

        receive_info_1 = players[0].call_summary().get(PlayerMethod.RECEIVE_INFO, 0)
        receive_info_2 = players[1].call_summary().get(PlayerMethod.RECEIVE_INFO, 0)
        assert receive_info_1 == receive_info_2
        assert 100 <= receive_info_1 <= 1000

    def test_game_play_calls_update_state_often_enough(self):
        """Test that play calls update_state frequently."""
        players = play_random_game(2022)

        update_state_1 = players[0].call_summary().get(PlayerMethod.UPDATE_STATE, 0)
        update_state_2 = players[1].call_summary().get(PlayerMethod.UPDATE_STATE, 0)
        assert update_state_1 == update_state_2
        assert 100 <= update_state_1 <= 1000

    def test_game_play_calls_set_initial_ticket_choice(self):
        """Test that play calls set_initial_ticket_choice."""
        for player in play_random_game(2023):
            call_summary = player.call_summary()
            assert call_summary.get(PlayerMethod.SET_INITIAL_TICKET_CHOICE, 0) == 1
            assert len(player.all_tickets_seen[0]) == 5

    def test_game_play_calls_set_initial_ticket_choice_first_then_choose_initial_tickets(self):
        """Test the order of initial ticket calls."""
        for player in play_random_game(2024):
            filtered_calls = [
                m for m in player.calls
                if m not in (PlayerMethod.INIT_PLAYERS, PlayerMethod.RECEIVE_INFO, PlayerMethod.UPDATE_STATE)
            ][:3]

            expected = [
                PlayerMethod.SET_INITIAL_TICKET_CHOICE,
                PlayerMethod.CHOOSE_INITIAL_TICKETS,
                PlayerMethod.NEXT_TURN,
            ]
            assert filtered_calls == expected

    def test_game_play_calls_choose_tickets_when_player_draws_tickets(self):
        """Test that choose_tickets is called when drawing tickets."""
        ticket_bag_builder = {}
        for player in play_random_game(2025):
            draw_tickets_turns_count = sum(
                1 for t in player.all_turns if t == TurnKind.DRAW_TICKETS
            )
            choose_tickets_calls_count = sum(
                1 for c in player.calls if c == PlayerMethod.CHOOSE_TICKETS
            )
            assert draw_tickets_turns_count > 0
            assert draw_tickets_turns_count == choose_tickets_calls_count

            for bag in player.all_tickets_seen:
                for ticket in bag:
                    ticket_bag_builder[ticket] = ticket_bag_builder.get(ticket, 0) + 1

        all_tickets_bag = SortedBag.from_iterable(ChMap.all_tickets())
        assert SortedBag(ticket_bag_builder) == all_tickets_bag

    def test_game_play_updates_state_between_card_draws(self):
        """Test that state is updated between card draws."""
        for player in play_random_game(2026):
            filtered_calls = [
                m for m in player.calls
                if m in (PlayerMethod.UPDATE_STATE, PlayerMethod.DRAW_SLOT)
            ]
            prev_call = PlayerMethod.UPDATE_STATE
            for call in filtered_calls:
                if call == PlayerMethod.DRAW_SLOT:
                    assert prev_call == PlayerMethod.UPDATE_STATE
                prev_call = call

    def test_game_play_calls_choose_additional_cards_at_least_once(self):
        """Test that choose_additional_cards is called at least once."""
        for player in play_random_game(2027):
            assert player.call_summary().get(PlayerMethod.CHOOSE_ADDITIONAL_CARDS, 0) != 0
