from enum import Enum


class Goal(str, Enum):
    SERIOUS = "серьёзные_отношения"
    DATES = "встречи"
    FRIENDSHIP = "общение"
    UNKNOWN = "не_знаю"


class Gender(str, Enum):
    MALE = "мужчина"
    FEMALE = "женщина"
    OTHER = "другое"


class Seeking(str, Enum):
    MALE = "мужчину"
    FEMALE = "женщину"
    ANY = "не_важно"


class Platform(str, Enum):
    TWINBY = "twinby"
    LEONARDO = "leonardo"
    BOTH = "both"


class CommunicationStyle(str, Enum):
    SERIOUS = "серьёзный"
    PLAYFUL = "игривый"
    ROMANTIC = "романтичный"
    MIXED = "смешанный"


class MessageRole(str, Enum):
    USER = "user"
    MATCH = "match"
