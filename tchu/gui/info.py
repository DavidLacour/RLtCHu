"""Info class for generating game messages - matching Java Info.java."""

from typing import List, TYPE_CHECKING

from .strings import Strings, StringsFr, StringsEn

if TYPE_CHECKING:
    from ..game.card import Card
    from ..game.route import Route
    from ..game.trail import Trail
    from ..game.sorted_bag import SortedBag


class Info:
    """
    Generates information messages about game events.
    Messages are generated for a specific player whose name is passed to the constructor.
    This class matches the Java Info.java implementation.
    """

    def __init__(self, player_name: str, strings_class=None):
        """
        Construct an Info generator for the given player.

        Args:
            player_name: The name of the player
            strings_class: The strings class to use (defaults to Strings)
        """
        self._player_name = player_name
        self._strings = strings_class or Strings

    @staticmethod
    def card_name(card: 'Card', count: int, strings_class=None) -> str:
        """
        Return the name of the given card, properly pluralized.

        Args:
            card: The card
            count: The count (for pluralization)
            strings_class: The strings class to use

        Returns:
            The card name with plural suffix if needed
        """
        s = strings_class or Strings
        card_names = {
            "BLACK": s.BLACK_CARD,
            "VIOLET": s.VIOLET_CARD,
            "BLUE": s.BLUE_CARD,
            "GREEN": s.GREEN_CARD,
            "YELLOW": s.YELLOW_CARD,
            "ORANGE": s.ORANGE_CARD,
            "RED": s.RED_CARD,
            "WHITE": s.WHITE_CARD,
            "LOCOMOTIVE": s.LOCOMOTIVE_CARD,
        }
        name = card_names.get(card.name, card.name.lower())
        return name + s.plural(count)

    @staticmethod
    def draw(player_names: List[str], points: int, strings_class=None) -> str:
        """
        Return a message declaring the given players tied with the given points.

        Args:
            player_names: The names of the tied players
            points: The points each player has

        Returns:
            The draw message
        """
        s = strings_class or Strings
        return s.DRAW % (s.AND_SEPARATOR.join(player_names), points)

    def will_play_first(self) -> str:
        """Return a message declaring this player will play first."""
        return self._strings.WILL_PLAY_FIRST % self._player_name

    def kept_tickets(self, count: int) -> str:
        """Return a message declaring how many tickets this player kept."""
        return self._strings.KEPT_N_TICKETS % (
            self._player_name, count, self._strings.plural(count)
        )

    def can_play(self) -> str:
        """Return a message declaring it's this player's turn."""
        return self._strings.CAN_PLAY % self._player_name

    def drew_tickets(self, count: int) -> str:
        """Return a message declaring this player drew tickets."""
        return self._strings.DREW_TICKETS % (
            self._player_name, count, self._strings.plural(count)
        )

    def drew_blind_card(self) -> str:
        """Return a message declaring this player drew a blind card."""
        return self._strings.DREW_BLIND_CARD % self._player_name

    def drew_visible_card(self, card: 'Card') -> str:
        """Return a message declaring this player drew a visible card."""
        return self._strings.DREW_VISIBLE_CARD % (
            self._player_name, self.card_name(card, 1, self._strings)
        )

    def claimed_route(self, route: 'Route', cards: 'SortedBag[Card]') -> str:
        """Return a message declaring this player claimed a route."""
        return self._strings.CLAIMED_ROUTE % (
            self._player_name,
            self._route_name(route),
            self._cards_description(cards)
        )

    def attempts_tunnel_claim(self, route: 'Route', initial_cards: 'SortedBag[Card]') -> str:
        """Return a message declaring this player attempts to claim a tunnel."""
        return self._strings.ATTEMPTS_TUNNEL_CLAIM % (
            self._player_name,
            self._route_name(route),
            self._cards_description(initial_cards)
        )

    def drew_additional_cards(self, drawn_cards: 'SortedBag[Card]', additional_cost: int) -> str:
        """Return a message about additional cards drawn and their cost."""
        base = self._strings.ADDITIONAL_CARDS_ARE % self._cards_description(drawn_cards)
        if additional_cost == 0:
            return base + self._strings.NO_ADDITIONAL_COST
        else:
            return base + self._strings.SOME_ADDITIONAL_COST % (
                additional_cost, self._strings.plural(additional_cost)
            )

    def did_not_claim_route(self, route: 'Route') -> str:
        """Return a message declaring this player didn't claim a route."""
        return self._strings.DID_NOT_CLAIM_ROUTE % (
            self._player_name, self._route_name(route)
        )

    def last_turn_begins(self, car_count: int) -> str:
        """Return a message declaring the last turn begins."""
        return self._strings.LAST_TURN_BEGINS % (
            self._player_name, car_count, self._strings.plural(car_count)
        )

    def gets_longest_trail_bonus(self, longest_trail: 'Trail') -> str:
        """Return a message declaring this player gets the longest trail bonus."""
        trail_name = (longest_trail.station1.name +
                      self._strings.EN_DASH_SEPARATOR +
                      longest_trail.station2.name)
        return self._strings.GETS_BONUS % (self._player_name, trail_name)

    def won(self, points: int, loser_points: int) -> str:
        """Return a message declaring this player won."""
        return self._strings.WINS % (
            self._player_name,
            points, self._strings.plural(points),
            loser_points, self._strings.plural(loser_points)
        )

    def player_stats(self, ticket_count: int, card_count: int, car_count: int, claim_points: int) -> str:
        """Return the player stats string."""
        return self._strings.PLAYER_STATS % (
            self._player_name, ticket_count, card_count, car_count, claim_points
        )

    def _route_name(self, route: 'Route') -> str:
        """Return the name of a route (station1 – station2)."""
        return (route.station1.name +
                self._strings.EN_DASH_SEPARATOR +
                route.station2.name)

    def _cards_description(self, cards: 'SortedBag[Card]') -> str:
        """Return a description of a set of cards."""
        from ..game.card import Card

        parts = []
        # Sort cards by count ascending, then by enum order for ties (matches Java)
        unique_cards = list(cards.to_set())
        sorted_cards = sorted(unique_cards, key=lambda c: (cards.count_of(c), list(Card).index(c)))
        for card in sorted_cards:
            count = cards.count_of(card)
            parts.append(f"{count} {self.card_name(card, count, self._strings)}")

        if not parts:
            return ""
        elif len(parts) == 1:
            return parts[0]
        else:
            # Join all but last with ", ", then add "and" before last
            all_but_last = ", ".join(parts[:-1])
            return all_but_last + self._strings.AND_SEPARATOR + parts[-1]
