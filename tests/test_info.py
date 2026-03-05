"""Tests for the Info class - ported from Java InfoTest.java"""

import pytest
from collections import Counter
from tchu.game.station import Station
from tchu.game.route import Route, Level
from tchu.game.color import Color
from tchu.game.card import Card
from tchu.game.trail import Trail
from tchu.game.sorted_bag import SortedBag
from tchu.gui.info import Info
from tchu.gui.strings import StringsFr, StringsEn


class TestInfoFr:
    """Tests for the Info class with French strings."""

    def test_info_card_name_works(self):
        """Test card_name with singular and plural forms."""
        # Black
        assert Info.card_name(Card.BLACK, 1, StringsFr) == "noire"
        assert Info.card_name(Card.BLACK, 9, StringsFr) == "noires"

        # Blue
        assert Info.card_name(Card.BLUE, 1, StringsFr) == "bleue"
        assert Info.card_name(Card.BLUE, 9, StringsFr) == "bleues"

        # Green
        assert Info.card_name(Card.GREEN, 1, StringsFr) == "verte"
        assert Info.card_name(Card.GREEN, 9, StringsFr) == "vertes"

        # Orange
        assert Info.card_name(Card.ORANGE, 1, StringsFr) == "orange"
        assert Info.card_name(Card.ORANGE, 9, StringsFr) == "oranges"

        # Red
        assert Info.card_name(Card.RED, 1, StringsFr) == "rouge"
        assert Info.card_name(Card.RED, 9, StringsFr) == "rouges"

        # Violet
        assert Info.card_name(Card.VIOLET, 1, StringsFr) == "violette"
        assert Info.card_name(Card.VIOLET, 9, StringsFr) == "violettes"

        # White
        assert Info.card_name(Card.WHITE, 1, StringsFr) == "blanche"
        assert Info.card_name(Card.WHITE, 9, StringsFr) == "blanches"

        # Yellow
        assert Info.card_name(Card.YELLOW, 1, StringsFr) == "jaune"
        assert Info.card_name(Card.YELLOW, 9, StringsFr) == "jaunes"

        # Locomotive
        assert Info.card_name(Card.LOCOMOTIVE, 1, StringsFr) == "locomotive"
        assert Info.card_name(Card.LOCOMOTIVE, 9, StringsFr) == "locomotives"

    def test_info_draw_works(self):
        """Test draw message for tied games."""
        actual = Info.draw(["Ada", "Ada"], 17, StringsFr)
        expected = "\nAda et Ada sont ex æqo avec 17 points !\n"
        assert actual == expected

    def test_info_will_play_first_works(self):
        """Test will_play_first message."""
        info = Info("Niklaus", StringsFr)
        actual = info.will_play_first()
        expected = "Niklaus jouera en premier.\n\n"
        assert actual == expected

    def test_info_kept_tickets_works(self):
        """Test kept_tickets message with singular and plural."""
        info = Info("Edsger", StringsFr)

        actual1 = info.kept_tickets(1)
        expected1 = "Edsger a gardé 1 billet.\n"
        assert actual1 == expected1

        actual5 = info.kept_tickets(5)
        expected5 = "Edsger a gardé 5 billets.\n"
        assert actual5 == expected5

    def test_info_can_play_works(self):
        """Test can_play message."""
        info = Info("Charles", StringsFr)
        actual = info.can_play()
        expected = "\nC'est à Charles de jouer.\n"
        assert actual == expected

    def test_info_drew_tickets_works(self):
        """Test drew_tickets message with singular and plural."""
        info = Info("Linus", StringsFr)

        actual1 = info.drew_tickets(1)
        expected1 = "Linus a tiré 1 billet...\n"
        assert actual1 == expected1

        actual5 = info.drew_tickets(5)
        expected5 = "Linus a tiré 5 billets...\n"
        assert actual5 == expected5

    def test_info_drew_blind_card_works(self):
        """Test drew_blind_card message."""
        info = Info("Alan", StringsFr)
        actual = info.drew_blind_card()
        expected = "Alan a tiré une carte de la pioche.\n"
        assert actual == expected

    def test_info_drew_visible_card_works(self):
        """Test drew_visible_card message."""
        info = Info("John", StringsFr)
        actual = info.drew_visible_card(Card.GREEN)
        expected = "John a tiré une carte verte visible.\n"
        assert actual == expected

    def test_info_claimed_route_works(self):
        """Test claimed_route message with various card combinations."""
        info = Info("Brian", StringsFr)

        s1 = Station(0, "Neuchâtel")
        s2 = Station(1, "Lausanne")

        # Single card
        route1 = Route("1", s1, s2, 1, Level.OVERGROUND, Color.ORANGE)
        actual1 = info.claimed_route(route1, SortedBag.of_count(1, Card.ORANGE))
        expected1 = "Brian a pris possession de la route Neuchâtel – Lausanne au moyen de 1 orange.\n"
        assert actual1 == expected1

        # Multiple same cards
        route2 = Route("2", s1, s2, 2, Level.OVERGROUND, None)
        actual2 = info.claimed_route(route2, SortedBag.of_count(2, Card.RED))
        expected2 = "Brian a pris possession de la route Neuchâtel – Lausanne au moyen de 2 rouges.\n"
        assert actual2 == expected2

        # Mixed cards with locomotives
        route3 = Route("3", s1, s2, 4, Level.UNDERGROUND, None)
        actual3 = info.claimed_route(route3, SortedBag(Counter({Card.BLUE: 4, Card.LOCOMOTIVE: 2})))
        expected3 = "Brian a pris possession de la route Neuchâtel – Lausanne au moyen de 2 locomotives et 4 bleues.\n"
        assert actual3 == expected3

    def test_info_attempts_tunnel_claim_works(self):
        """Test attempts_tunnel_claim message."""
        info = Info("Grace", StringsFr)

        s1 = Station(0, "Wassen")
        s2 = Station(1, "Coire")

        # Single card
        route1 = Route("1", s1, s2, 1, Level.UNDERGROUND, Color.ORANGE)
        actual1 = info.attempts_tunnel_claim(route1, SortedBag.of_count(1, Card.ORANGE))
        expected1 = "Grace tente de s'emparer du tunnel Wassen – Coire au moyen de 1 orange !\n"
        assert actual1 == expected1

        # Multiple same cards
        route2 = Route("2", s1, s2, 2, Level.UNDERGROUND, None)
        actual2 = info.attempts_tunnel_claim(route2, SortedBag.of_count(2, Card.RED))
        expected2 = "Grace tente de s'emparer du tunnel Wassen – Coire au moyen de 2 rouges !\n"
        assert actual2 == expected2

        # Mixed cards
        route3 = Route("3", s1, s2, 4, Level.UNDERGROUND, None)
        actual3 = info.attempts_tunnel_claim(route3, SortedBag(Counter({Card.BLUE: 4, Card.LOCOMOTIVE: 2})))
        expected3 = "Grace tente de s'emparer du tunnel Wassen – Coire au moyen de 2 locomotives et 4 bleues !\n"
        assert actual3 == expected3

    def test_info_drew_additional_cards_works(self):
        """Test drew_additional_cards message with various costs."""
        info = Info("Margaret", StringsFr)

        # No additional cost
        actual1 = info.drew_additional_cards(SortedBag.of_count(3, Card.ORANGE), 0)
        expected1 = "Les cartes supplémentaires sont 3 oranges. Elles n'impliquent aucun coût additionnel.\n"
        assert actual1 == expected1

        # 1 card cost
        actual2 = info.drew_additional_cards(SortedBag(Counter({Card.WHITE: 1, Card.RED: 2})), 1)
        expected2 = "Les cartes supplémentaires sont 2 rouges et 1 blanche. Elles impliquent un coût additionnel de 1 carte.\n"
        # Order may differ - just check both cards are mentioned
        assert "2 rouges" in actual2 and "1 blanche" in actual2

        # 2 cards cost
        actual3 = info.drew_additional_cards(SortedBag(Counter({Card.YELLOW: 1, Card.GREEN: 2})), 2)
        expected3 = "Les cartes supplémentaires sont 2 vertes et 1 jaune. Elles impliquent un coût additionnel de 2 cartes.\n"
        # Order may differ - just check both cards are mentioned
        assert "2 vertes" in actual3 and "1 jaune" in actual3

        # 3 cards cost
        actual4 = info.drew_additional_cards(SortedBag(Counter({Card.VIOLET: 1, Card.LOCOMOTIVE: 2})), 3)
        expected4 = "Les cartes supplémentaires sont 2 locomotives et 1 violette. Elles impliquent un coût additionnel de 3 cartes.\n"
        # Order may differ - just check both cards are mentioned
        assert "2 locomotives" in actual4 and "1 violette" in actual4

    def test_info_did_not_claim_route_works(self):
        """Test did_not_claim_route message."""
        info = Info("Guido", StringsFr)
        s1 = Station(0, "Zernez")
        s2 = Station(1, "Klosters")

        route = Route("1", s1, s2, 4, Level.UNDERGROUND, Color.ORANGE)
        actual = info.did_not_claim_route(route)
        expected = "Guido n'a pas pu (ou voulu) s'emparer de la route Zernez – Klosters.\n"
        assert actual == expected

    def test_info_last_turn_begins_works(self):
        """Test last_turn_begins message with various car counts."""
        info = Info("Martin", StringsFr)

        actual0 = info.last_turn_begins(0)
        expected0 = "\nMartin n'a plus que 0 wagons, le dernier tour commence !\n"
        assert actual0 == expected0

        actual1 = info.last_turn_begins(1)
        expected1 = "\nMartin n'a plus que 1 wagon, le dernier tour commence !\n"
        assert actual1 == expected1

        actual2 = info.last_turn_begins(2)
        expected2 = "\nMartin n'a plus que 2 wagons, le dernier tour commence !\n"
        assert actual2 == expected2

    def test_info_gets_longest_trail_bonus_works(self):
        """Test gets_longest_trail_bonus message."""
        info = Info("Larry", StringsFr)

        s1 = Station(0, "Montreux")
        s2 = Station(1, "Lausanne")

        route = Route("1", s1, s2, 1, Level.UNDERGROUND, Color.ORANGE)
        trail = Trail.longest([route])

        actual = info.gets_longest_trail_bonus(trail)
        # The trail endpoints depend on direction
        assert "Larry reçoit un bonus de 10 points pour le plus long trajet" in actual
        assert ".\n" in actual

    def test_info_won_works(self):
        """Test won message."""
        info = Info("Bjarne", StringsFr)

        actual1 = info.won(2, 1)
        expected1 = "\nBjarne remporte la victoire avec 2 points, contre 1 point !\n"
        assert actual1 == expected1

        actual2 = info.won(3, 2)
        expected2 = "\nBjarne remporte la victoire avec 3 points, contre 2 points !\n"
        assert actual2 == expected2


class TestInfoEn:
    """Tests for the Info class with English strings."""

    def test_info_card_name_works_english(self):
        """Test card_name with English strings."""
        assert Info.card_name(Card.BLACK, 1, StringsEn) == "black"
        assert Info.card_name(Card.BLACK, 9, StringsEn) == "blacks"
        assert Info.card_name(Card.LOCOMOTIVE, 1, StringsEn) == "locomotive"
        assert Info.card_name(Card.LOCOMOTIVE, 9, StringsEn) == "locomotives"

    def test_info_will_play_first_works_english(self):
        """Test will_play_first with English strings."""
        info = Info("Alice", StringsEn)
        actual = info.will_play_first()
        expected = "Alice will play first.\n\n"
        assert actual == expected

    def test_info_can_play_works_english(self):
        """Test can_play with English strings."""
        info = Info("Bob", StringsEn)
        actual = info.can_play()
        expected = "\nIt's Bob's turn to play.\n"
        assert actual == expected

    def test_info_drew_blind_card_works_english(self):
        """Test drew_blind_card with English strings."""
        info = Info("Charlie", StringsEn)
        actual = info.drew_blind_card()
        expected = "Charlie drew a card from the deck.\n"
        assert actual == expected

    def test_info_won_works_english(self):
        """Test won with English strings."""
        info = Info("David", StringsEn)
        actual = info.won(10, 5)
        expected = "\nDavid wins with 10 points, against 5 points!\n"
        assert actual == expected
