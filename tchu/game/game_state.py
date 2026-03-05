"""GameState - Complete game state including private information."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Optional
import random

from .public_game_state import PublicGameState
from .player_id import PlayerId, ALL as ALL_PLAYERS, COUNT as PLAYER_COUNT
from .card_state import CardState
from .player_state import PlayerState
from .public_player_state import PublicPlayerState
from .ticket import Ticket
from .card import Card
from .route import Route
from .deck import Deck
from .sorted_bag import SortedBag
from . import constants


@dataclass(frozen=True, slots=True)
class GameState(PublicGameState):
    """
    Complete game state including all private information.

    Extends PublicGameState with:
    - The ticket deck
    - Complete card state (including deck/discard contents)
    - Complete player states (including hands and tickets)
    """

    _tickets: Deck  # Deck[Ticket]
    _card_state: CardState
    _player_states: tuple  # tuple[PlayerState, PlayerState]

    def __post_init__(self):
        """Validate state after initialization."""
        # Note: we skip parent __post_init__ and do our own validation
        # because we have enhanced types
        if self.tickets_count < 0:
            raise ValueError(f"Tickets count must be non-negative")
        if len(self._player_states) != PLAYER_COUNT:
            raise ValueError(f"Must have {PLAYER_COUNT} player states")

    @classmethod
    def initial(cls, tickets: SortedBag[Ticket], rng: random.Random) -> GameState:
        """
        Create the initial game state.

        Args:
            tickets: All tickets to use in the game
            rng: Random number generator for shuffling

        Returns:
            A new GameState ready to start the game
        """
        # Shuffle tickets
        ticket_deck = Deck.of(tickets, rng)

        # Shuffle cards and create card state
        card_deck = Deck.of(constants.ALL_CARDS, rng)
        card_state = CardState.of(card_deck)

        # Deal initial cards to each player
        player_states = []
        temp_card_state = card_state
        for _ in ALL_PLAYERS:
            initial_cards = temp_card_state._deck.top_cards(constants.INITIAL_CARDS_COUNT)
            temp_card_state = CardState(
                face_up_cards=temp_card_state.face_up_cards,
                deck_size=temp_card_state._deck.size() - constants.INITIAL_CARDS_COUNT,
                discards_size=temp_card_state.discards_size,
                _deck=temp_card_state._deck.without_top_cards(constants.INITIAL_CARDS_COUNT),
                _discards=temp_card_state._discards,
            )
            player_states.append(PlayerState.initial(initial_cards))

        # Randomly choose first player
        first_player = rng.choice(ALL_PLAYERS)

        # Create public player states from private ones
        public_player_states = tuple(
            PublicPlayerState(ps.ticket_count, ps.card_count, ps.routes)
            for ps in player_states
        )

        return cls(
            tickets_count=ticket_deck.size(),
            card_state=temp_card_state,  # Public view
            current_player_id=first_player,
            player_states=public_player_states,
            last_player=None,
            _tickets=ticket_deck,
            _card_state=temp_card_state,
            _player_states=tuple(player_states),
        )

    def player_state_full(self, player_id: PlayerId) -> PlayerState:
        """Return the complete state of the given player."""
        return self._player_states[player_id.value - 1]

    def current_player_state_full(self) -> PlayerState:
        """Return the current player's complete state."""
        return self.player_state_full(self.current_player_id)

    def top_tickets(self, count: int) -> SortedBag[Ticket]:
        """Return the top tickets from the deck."""
        return self._tickets.top_cards(count)

    def without_top_tickets(self, count: int) -> GameState:
        """Return a new state without the top tickets."""
        new_ticket_deck = self._tickets.without_top_cards(count)
        return self._with_updated(tickets=new_ticket_deck)

    def top_card(self) -> Card:
        """Return the top card of the draw deck."""
        return self._card_state.top_deck_card()

    def without_top_card(self) -> GameState:
        """Return a new state without the top card."""
        new_card_state = self._card_state.without_top_deck_card()
        return self._with_updated(card_state=new_card_state)

    def with_more_discarded_cards(self, cards: SortedBag[Card]) -> GameState:
        """Return a new state with additional discarded cards."""
        new_card_state = self._card_state.with_more_discarded_cards(cards)
        return self._with_updated(card_state=new_card_state)

    def with_cards_deck_recreated_if_needed(self, rng: random.Random) -> GameState:
        """
        Return a new state with the deck recreated from discards if empty.

        If the deck is not empty, returns self unchanged.
        """
        if not self._card_state.is_deck_empty:
            return self
        return self._with_updated(
            card_state=self._card_state.with_deck_recreated_from_discards(rng)
        )

    def with_initially_chosen_tickets(
        self, player_id: PlayerId, chosen_tickets: SortedBag[Ticket]
    ) -> GameState:
        """Return a new state with the player's initially chosen tickets."""
        return self._with_player_state(
            player_id,
            self.player_state_full(player_id).with_added_tickets(chosen_tickets),
        )

    def with_chosen_additional_tickets(
        self, drawn_tickets: SortedBag[Ticket], chosen_tickets: SortedBag[Ticket]
    ) -> GameState:
        """
        Return a new state after a player chose tickets mid-game.

        Args:
            drawn_tickets: All tickets that were drawn
            chosen_tickets: The tickets the player chose to keep

        Raises:
            ValueError: If chosen_tickets is not a subset of drawn_tickets
        """
        if not drawn_tickets.contains_bag(chosen_tickets):
            raise ValueError("Chosen tickets must be a subset of drawn tickets")

        # Add chosen tickets to current player
        new_state = self._with_player_state(
            self.current_player_id,
            self.current_player_state_full().with_added_tickets(chosen_tickets),
        )
        return new_state

    def with_drawn_face_up_card(self, slot: int) -> GameState:
        """Return a new state after drawing a face-up card."""
        card = self._card_state.face_up_card(slot)
        new_card_state = self._card_state.with_drawn_face_up_card(slot)
        new_player_state = self.current_player_state_full().with_added_card(card)

        return self._with_updated(card_state=new_card_state)._with_player_state(
            self.current_player_id, new_player_state
        )

    def with_blindly_drawn_card(self) -> GameState:
        """Return a new state after drawing the top deck card."""
        card = self._card_state.top_deck_card()
        new_card_state = self._card_state.without_top_deck_card()
        new_player_state = self.current_player_state_full().with_added_card(card)

        return self._with_updated(card_state=new_card_state)._with_player_state(
            self.current_player_id, new_player_state
        )

    def with_claimed_route(self, route: Route, cards: SortedBag[Card]) -> GameState:
        """Return a new state after claiming a route."""
        new_player_state = self.current_player_state_full().with_claimed_route(route, cards)
        new_card_state = self._card_state.with_more_discarded_cards(cards)

        return self._with_updated(card_state=new_card_state)._with_player_state(
            self.current_player_id, new_player_state
        )

    def last_turn_begins(self) -> bool:
        """Return True if this is the start of the last turn."""
        return (
            self.last_player is None
            and self.current_player_state_full().car_count() <= 2
        )

    def for_next_turn(self) -> GameState:
        """Return a new state for the next player's turn."""
        next_player = self.current_player_id.next()

        # Check if we need to set last_player
        new_last_player = self.last_player
        if self.last_player is None and self.current_player_state_full().car_count() <= 2:
            new_last_player = self.current_player_id

        # Create public player states
        public_player_states = tuple(
            PublicPlayerState(ps.ticket_count, ps.card_count, ps.routes)
            for ps in self._player_states
        )

        return GameState(
            tickets_count=self._tickets.size(),
            card_state=self._card_state,
            current_player_id=next_player,
            player_states=public_player_states,
            last_player=new_last_player,
            _tickets=self._tickets,
            _card_state=self._card_state,
            _player_states=self._player_states,
        )

    def _with_updated(
        self,
        tickets: Optional[Deck] = None,
        card_state: Optional[CardState] = None,
    ) -> GameState:
        """Helper to create a new state with updated components."""
        new_tickets = tickets if tickets is not None else self._tickets
        new_card_state = card_state if card_state is not None else self._card_state

        public_player_states = tuple(
            PublicPlayerState(ps.ticket_count, ps.card_count, ps.routes)
            for ps in self._player_states
        )

        return GameState(
            tickets_count=new_tickets.size(),
            card_state=new_card_state,
            current_player_id=self.current_player_id,
            player_states=public_player_states,
            last_player=self.last_player,
            _tickets=new_tickets,
            _card_state=new_card_state,
            _player_states=self._player_states,
        )

    def _with_player_state(self, player_id: PlayerId, new_state: PlayerState) -> GameState:
        """Helper to create a new state with an updated player state."""
        idx = player_id.value - 1
        new_player_states = list(self._player_states)
        new_player_states[idx] = new_state

        public_player_states = tuple(
            PublicPlayerState(ps.ticket_count, ps.card_count, ps.routes)
            for ps in new_player_states
        )

        return GameState(
            tickets_count=self._tickets.size(),
            card_state=self._card_state,
            current_player_id=self.current_player_id,
            player_states=public_player_states,
            last_player=self.last_player,
            _tickets=self._tickets,
            _card_state=self._card_state,
            _player_states=tuple(new_player_states),
        )
