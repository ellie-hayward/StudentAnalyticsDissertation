from constants.interaction_types import INTERACTION_TYPES

# Actions: "internal" opens /content?type=<key>&week=<week> in the app
#          "external" opens an external URL

CONTENT_TYPES = {
    "glossary": {
        **INTERACTION_TYPES["glossary"],
        "action": "internal",
        "count": 3,
    },
    "htmlactivity": {
        **INTERACTION_TYPES["htmlactivity"],
        "action": "internal",
        "count": 3,
    },
    "oucontent": {
        **INTERACTION_TYPES["oucontent"],
        "action": "internal",
        "count": 7,
    },
    "repeatactivity": {
        **INTERACTION_TYPES["repeatactivity"],
        "action": "internal",
        "count": 3,
    },
    "resource": {
        **INTERACTION_TYPES["resource"],
        "action": "external",
        "count": 7,
    },
    "url": {
        **INTERACTION_TYPES["url"],
        "action": "external",
        "count": 8,
    },
}
