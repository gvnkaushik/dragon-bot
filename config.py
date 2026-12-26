# Change these if you like. Secrets go in GitHub, never here.
HANDLE = "@dragging.on"
GEMINI_MODEL = "gemini-3.8-flash"
API = "https://graph.instagram.com/v26.0"

THEMES = {
    "funny": "laugh-out-loud lazy humour",
    "relatable": "everyday moments people tag friends in: sleep, phone, work, money",
    "emotional": "tender feelings such as missing someone or growing up, never hopeless",
    "comfort": "warm reassurance after a hard day",
}
MOODS = ["lofi", "beach", "dreamy", "bouncy"]
STYLES = ["white", "gold"]
TAGS = {
    "chill": "#chillvibes #dragon #unbothered #quotes #relatable",
    "funny": "#funnyquotes #dragonart #mood #lazyday #humor",
    "calm": "#dailyquotes #innerpeace #dragons #slowliving #thoughts",
}
# Any quote containing one of these words is thrown away.
BLOCKED = """god allah jesus jihad hindu muslim christian sikh islam temple mosque
church religion caste dalit brahmin modi gandhi bjp congress election vote politics
government police army pakistan china kashmir riot war bomb kill murder die dead death
suicide blood gun knife drug weed alcohol beer sex sexy nude porn rape fat ugly idiot
stupid hate race black gay lesbian trans woman women girl boy child kid""".split()
