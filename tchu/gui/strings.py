"""Localization strings for the GUI - matching Java StringsFr/StringsEn."""


def plural(value: int) -> str:
    """Return 's' for plural or empty string for singular."""
    return "" if abs(value) == 1 else "s"


class StringsFr:
    """French strings for game messages - matching Java StringsFr.java."""

    # Card names
    BLACK_CARD = "noire"
    BLUE_CARD = "bleue"
    GREEN_CARD = "verte"
    ORANGE_CARD = "orange"
    RED_CARD = "rouge"
    VIOLET_CARD = "violette"
    WHITE_CARD = "blanche"
    YELLOW_CARD = "jaune"
    LOCOMOTIVE_CARD = "locomotive"

    # Button labels
    TICKETS = "Billets"
    CARDS = "Cartes"
    CHOOSE = "Choisir"

    # Window titles
    TICKETS_CHOICE = "Choix de billets"
    CARDS_CHOICE = "Choix de cartes"

    # Prompts
    CHOOSE_TICKETS = "Choisissez au moins %s billet%s parmi ceux-ci :"
    CHOOSE_CARDS = "Choisissez les cartes à utiliser pour vous emparer de cette route :"
    CHOOSE_ADDITIONAL_CARDS = ("Choisissez les cartes supplémentaires à utiliser pour vous"
                               " emparer de ce tunnel (ou aucune pour annuler et passer votre tour) :")

    # Game progress messages
    WILL_PLAY_FIRST = "%s jouera en premier.\n\n"
    KEPT_N_TICKETS = "%s a gardé %s billet%s.\n"
    CAN_PLAY = "\nC'est à %s de jouer.\n"
    DREW_TICKETS = "%s a tiré %s billet%s...\n"
    DREW_BLIND_CARD = "%s a tiré une carte de la pioche.\n"
    DREW_VISIBLE_CARD = "%s a tiré une carte %s visible.\n"
    CLAIMED_ROUTE = "%s a pris possession de la route %s au moyen de %s.\n"
    ATTEMPTS_TUNNEL_CLAIM = "%s tente de s'emparer du tunnel %s au moyen de %s !\n"
    ADDITIONAL_CARDS_ARE = "Les cartes supplémentaires sont %s. "
    NO_ADDITIONAL_COST = "Elles n'impliquent aucun coût additionnel.\n"
    SOME_ADDITIONAL_COST = "Elles impliquent un coût additionnel de %s carte%s.\n"
    DID_NOT_CLAIM_ROUTE = "%s n'a pas pu (ou voulu) s'emparer de la route %s.\n"
    LAST_TURN_BEGINS = "\n%s n'a plus que %s wagon%s, le dernier tour commence !\n"
    GETS_BONUS = "\n%s reçoit un bonus de 10 points pour le plus long trajet (%s).\n"
    WINS = "\n%s remporte la victoire avec %s point%s, contre %s point%s !\n"
    DRAW = "\n%s sont ex æqo avec %s points !\n"

    # Player stats
    PLAYER_STATS = " %s :\n– %s billets,\n– %s cartes,\n– %s wagons,\n– %s points."

    # Text separators
    AND_SEPARATOR = " et "
    EN_DASH_SEPARATOR = " – "

    # Player names (default)
    PLAYER_1 = "Joueur 1"
    PLAYER_2 = "Joueur 2"

    @staticmethod
    def plural(value: int) -> str:
        return plural(value)


class StringsEn:
    """English strings for game messages."""

    # Card names
    BLACK_CARD = "black"
    BLUE_CARD = "blue"
    GREEN_CARD = "green"
    ORANGE_CARD = "orange"
    RED_CARD = "red"
    VIOLET_CARD = "violet"
    WHITE_CARD = "white"
    YELLOW_CARD = "yellow"
    LOCOMOTIVE_CARD = "locomotive"

    # Button labels
    TICKETS = "Tickets"
    CARDS = "Cards"
    CHOOSE = "Choose"

    # Window titles
    TICKETS_CHOICE = "Choose tickets"
    CARDS_CHOICE = "Choose cards"

    # Prompts
    CHOOSE_TICKETS = "Choose at least %s ticket%s from these:"
    CHOOSE_CARDS = "Choose the cards to use to claim this route:"
    CHOOSE_ADDITIONAL_CARDS = ("Choose additional cards to claim this tunnel"
                               " (or none to cancel and pass your turn):")

    # Game progress messages
    WILL_PLAY_FIRST = "%s will play first.\n\n"
    KEPT_N_TICKETS = "%s kept %s ticket%s.\n"
    CAN_PLAY = "\nIt's %s's turn to play.\n"
    DREW_TICKETS = "%s drew %s ticket%s...\n"
    DREW_BLIND_CARD = "%s drew a card from the deck.\n"
    DREW_VISIBLE_CARD = "%s drew a visible %s card.\n"
    CLAIMED_ROUTE = "%s claimed the route %s using %s.\n"
    ATTEMPTS_TUNNEL_CLAIM = "%s attempts to claim the tunnel %s using %s!\n"
    ADDITIONAL_CARDS_ARE = "The additional cards are %s. "
    NO_ADDITIONAL_COST = "They imply no additional cost.\n"
    SOME_ADDITIONAL_COST = "They imply an additional cost of %s card%s.\n"
    DID_NOT_CLAIM_ROUTE = "%s did not (or could not) claim the route %s.\n"
    LAST_TURN_BEGINS = "\n%s has only %s car%s left, the last turn begins!\n"
    GETS_BONUS = "\n%s receives a 10 point bonus for the longest trail (%s).\n"
    WINS = "\n%s wins with %s point%s, against %s point%s!\n"
    DRAW = "\n%s are tied with %s points!\n"

    # Player stats
    PLAYER_STATS = " %s:\n– %s tickets,\n– %s cards,\n– %s cars,\n– %s points."

    # Text separators
    AND_SEPARATOR = " and "
    EN_DASH_SEPARATOR = " – "

    # Player names (default)
    PLAYER_1 = "Player 1"
    PLAYER_2 = "Player 2"

    @staticmethod
    def plural(value: int) -> str:
        return plural(value)


# Default to English
Strings = StringsEn
