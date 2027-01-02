"""Which jobs are shown: tech roles in the USA. Hidden jobs stay in data/, so dedupe still knows them.

Title rules are checked in order and the first match wins:
  ALWAYS  core roles, whatever else the title says ("Software Engineer - Business Development Tools")
  NEVER   unwanted roles, even with a tech word in the title ("AI Tutor", "AI Product Manager")
  CLEAR   clearly tech work in any team ("Legal Data Analyst")
  NOT     non-tech teams ("Legal AI Intern")
  TECH    weaker tech words ("Cloud Consultant")
  vague   titles that say nothing about the field ("Engineering Intern"): shown, because hiding a real job is worse
No match: hidden."""
import re

from .normalize import STATES, clean_title


def _any(*parts):
    return re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)", re.I)


ENG = r"(?:engineer\w*|develop\w*|architect\w*)"

ALWAYS = _any(
    r"software (?:\w+ )?(?:engineer\w*|developer|development|intern)", r"programmers?", r"(?:web|game|full[- ]?stack) developer",
    r"business (?:systems? |data |process |intelligence |operations )?analysts?", r"(?:information )?systems? analysts?", r"forward deployed (?:\w+ )?engineer",
    r"infrastructure engineer(?= –)", r"business development (?:data|analyst)", r"product management (?:\w+ )?analyst",
    r"automation and simulation", r"information systems? security",
)
NEVER = _any(
    r"technicians?", r"tech \d", r"(?:pharmacy|transit|assistant) tech", r"server repair", r"(?:motherboard|server) (?:mb )?tester", r"tester (?:[-–] )?server\b.*", r"motherboard", r"sort and settle", r"robot (?:pilot|teleoperator)", r"stormwater", r"energy management", r"railcar", r"barista", r"cook", r"cashier", r"store ?# ?\d*", r"front end (?:manager|entry level)", r"front end/pic",
    r"nurs(?:e|ing)", r"dietitian", r"hospitalist", r"\w*oncologist", r"paralegal", r"tax llm", r"executive assistant", r"category manager", r"sms manager", r"production artist", r"attorney", r"librarian",
    r"tutor", r"annotators?", r"annotation", r"trainer", r"teacher", r"instructor", r"correspondent", r"writer", r"news editor", r"post-?doc\w*", r"predoctoral", r"coordinator",
    r"data (?:collection(?! engineer)|entry)", r"contributors?", r"evaluators?", r"rater", r"record(?:ing)? videos", r"data researcher", r"quality control", r"hiring managers", r"content creator",
    r"product (?:manager\w*|management|owner|marketing)", r"product line management", r"(?:program|project|change|account|sales|store|territory|office) (?:manager|management)",
    r"(?:job|career\w*|career services|business|content|curriculum|training|skill|community \w+|fragrance|email|creative) developer", r"business development", r"product developer",
    r"help ?desk", r"service ?desk", r"desktop support", r"(?:it|technical|technology|customer|tech|user) support(?! engineer)", r"support specialist", r"training and support",
    r"sales (?:engineer|representative|associate|development)", r"security (?:guard|officer|supervisor)", r"personal banker", r"relationship rep",
)
CLEAR = _any(
    r"software", r"softwareentwickler", r"logiciel", r"informatique", r"programmation", r"swe", r"sdet?", r"s/?w", r"programming", r"coding",
    r"full[- ]?stack", r"back[- ]?end", r"frontend", r"front[- ]?end (?:\w+ )?(?:software|web|engineer\w*|develop\w*|intern)", r"web (?:applications?|design|develop\w*|engineer\w*)",
    r"(?:apps?|applications?|mobile|android|ios|java|python|\.net|c\+\+|salesforce|servicenow|sap|erp|etl|database|sql|bi|game|ui|ux|web|cloud|api|platform|it|technology|agent|automation|ai|cuda|gpu|hpc|linux|windows|quant\w*|hardware|solutions?) " + ENG,
    r"data (?:\w+ )?(?:scien\w+|engineer\w*|analy\w+|architect\w*|warehous\w+|infrastructure|platform|infra|pipelines?)",
    r"ai (?:\w+ )?(?:engineer\w*|develop\w*|analysts?|research\w*|scientists?|automation)", r"analytics", r"bi (?:analyst|intern)", r"power bi",
    r"machine learning", r"deep learning", r"(?:ml|ai) ?ops", r"(?:ai)?ml", r"llms?", r"gen ?ai", r"generative ai", r"nlp", r"reinforcement learning", r"computer vision",
    r"(?:applied|computer) scientists?", r"applied science", r"computer (?:science|engineer\w*)", r"scientific computing", r"high performance computing", r"devops", r"devsecops", r"sre", r"site reliability",
    r"cyber\w*", r"(?:information|application|network|product|cloud|it|offensive|platform|infrastructure) security", r"security (?:engineer|analyst|research|operations)\w*", r"penetration test\w*",
    r"qa (?:engineer|analyst|tester|automation)\w*", r"quality assurance (?:test )?(?:engineer|analyst)\w*", r"test automation",
    r"business intelligence", r"(?:it|technology|technical|applications?|solutions?|product|implementation|integration|information|reporting|insights|digital|systems) (?:product |delivery )?analysts?",
    r"marketing (?:data|analyst|ai)", r"supply chain (?:data|artificial intelligence)", r"code audit",
    r"tech(?:nology)? intern(?:ship)?", r"recruitment opportunities(?: \(\w+\))? - technology",
    r"compiler\w*", r"embedded", r"firmware", r"fpga", r"field-programmable gate arrays?", r"asics?", r"quantitative", r"quants?", r"operations research",
)
NOT = _any(
    r"legal", r"tax", r"sales", r"recruit\w*", r"human resources", r"hr", r"hrbp", r"marketing", r"public affairs", r"comms", r"strategic communications",
    r"mechanical", r"chemical", r"chemist\w*", r"civil", r"structural", r"environmental", r"biologist", r"biologics", r"clinical", r"immuno\w*", r"virology", r"patient", r"pediatric\w*", r"epidemiolog\w*", r"cancer", r"in vivo", r"preclinical", r"cytometry", r"conservation",
    r"supply chain", r"procurement", r"construction", r"real estate", r"merchandis\w*", r"soccer", r"care", r"footwear", r"agronomy", r"agricultur\w*", r"homeless", r"housing", r"food",
    r"regulatory", r"audit\w*", r"accountant", r"accounting", r"paint", r"water", r"hseq", r"geology", r"meteorology", r"drilling", r"energy specialist", r"trial counsel", r"project controls", r"article control", r"media specialist",
)
TECH = _any(
    r"a\.?i\.?", r"artificial intelligence", r"(?<!st )(?<!st\. )(?<!saint )cloud", r"aws", r"azure", r"kubernetes", r"rtl", r"vlsi", r"soc", r"cpu", r"gpu", r"risc\S*", r"dram", r"hbm", r"serdes", r"rfic", r"pcb?", r"chips?", r"design for test", r"signal (?:integrity|and image)", r"radar\S*", r"sensors?",
    r"hardware", r"hw", r"electronics?", r"electrical", r"semiconductor", r"microelectronics", r"circuits?", r"analog", r"mixed[- ]signal", r"rf", r"radio frequency", r"wireless", r"digital (?:ic|design)", r"ic (?:design\w*|layout)", r"verification", r"physical design", r"silicon", r"signal processing", r"photonics?", r"optoelectronics?",
    r"robot\w*", r"autonomy", r"autonomous", r"perception", r"mechatronics", r"avionics", r"controls? (?:engineer|systems?|support engineer)\w*", r"controls/robotics", r"simulation", r"humanoid", r"embodied", r"localization", r"reconstruction", r"object detection", r"anomaly detection", r"speech", r"reasoning", r"agents?", r"super intelligence", r"physical intelligence",
    r"data", r"database", r"statistic\w*", r"informatics", r"econometrics", r"gis", r"geographic information", r"geospatial", r"algorithm\w*", r"computational", r"modell?ing", r"trad(?:er|ing) (?:tech\w*|tool|systems?)", r"risk model", r"financial engineering", r"quantum",
    r"information (?:technology|systems?|management|services)", r"it", r"technology", r"(?:tech|technical) (?:intern|summer|consult\w*|& transformation)", r"digital (?:\w+ )?(?:engineer\w*|platforms?|transformation|applications?|integration|innovation)", r"business solutions",
    r"systems? (?:\w+ )?(?:engineer|administrat|architect|integrat|design|research|modeler|eng)\w*", r"enterprise (?:applications?|architect\w*)", r"infrastructure", r"network(?:ing|s)? (?:engineer|administrat|operat|analyst|architect)\w*", r"networking", r"middleware", r"platforms?", r"solutions? architect\w*", r"forward deploy\w*",
    r"(?:performance|test|validation|integration|reliability|implementation|support|productivity|r&d|research|technical|sdk|runtime|growth|founding|gameplay|ecommerce|multimedia|anti-cheat|production|demo) engineer\w*", r"inference", r"test (?:development|systems?|analyst|lead)", r"testers?", r"qa",
    r"(?:applications?|integration|interactive) development", r"(?:applications?|apps?) (?:delivery|integration|specialist|intern\w*)", r"mobile applications?", r"automation", r"automated", r"digitali[sz]ation", r"(?:member of )?technical staff", r"mts", r"multi-?modal", r"(?:foundation\w*|diffusion|language) models?", r"human machine", r"computer", r"developers?", r"oracle", r"salesforce", r"servicenow", r"sap", r"erp", r"m365", r"wordpress", r"react", r"java", r"python", r"ios", r"android", r"\.net", r"linux", r"blockchain", r"crypto\w*", r"extended reality", r"vr", r"ux", r"ui",
    r"product (?:\w+ )?engineer\w*", r"architectures?", r"datapath", r"computing", r"app dev", r"apps", r"application (?:& |professional )?design\w*", r"website", r"web", r"google workspace", r"mod ?sim", r"m&s", r"fgpa", r"video generation", r"imaging", r"audio", r"end-to-end driving", r"on-device", r"entity resolution", r"knowledge engineer", r"agile", r"business (?:analysis|systems|consultant|process)", r"applications? systems", r"engineering systems", r"systems (?:assistant|intern)", r"dev ?sec", r"hitl engineer",
    r"eng(?:ineer)? ?(?:sr |prin |\w{1,3} )*[-–,]? ?(?:sys|systems|test|applications|integration)",
    r"^(?:\d{4} )?engineer(?:ing)? (?:intern(?:ship)?|new grad)(?= ?[-–,])", r"(?:gtm|optical|components?|servo|failure analysis|design evaluation|characterization|qubit|neural|e-?commerce(?: \S+){0,4}|its) engineer\w*",
    r"engineer(?: i{1,3}| \d)? ?[-,] ?(?:integration|applications|layout)", r"integration specialist", r"technical (?:innovation|integration|enablement)", r"(?:mobility|government) tech(?:nologies)? engineering", r"techstart",
    r"pdk", r"nvm", r"advanced packaging", r"device (?:integration|physics)", r"validation intern", r"(?:product|and) validation", r"mission (?:dev|applications)", r"finance engineering",
    r"app spt", r"epic analyst", r"metadata", r"sharepoint", r"internet", r"information risk", r"financial systems", r"personalization", r"nvidia",
    r"security", r"secruity", r"identity (?:and|&) access\w*", r"threat intelligence", r"csoc", r"formal methods", r"analyse d.affaires",
)
VAGUE = set("""intern interns internship internships co op coop new grad graduate early career entry level junior jr senior associate assistant student trainee apprentice
roles role applied undergraduate college university phd masters master s ms bs md summer spring fall winter and or the of a to for program opportunities multiple teams track
i ii iii engineer engineers engineering technical technologist research researcher scientist development product design r d specialist analyst fellow general generalist core""".split())


def is_vague(t):
    words = [w for w in re.findall(r"[a-z]+", t.lower())]
    return bool(words) and all(w in VAGUE for w in words)


def check(title):
    """(shown, rule name, matched words)"""
    t = clean_title(title)
    for shown, name, rule in ((True, "always", ALWAYS), (False, "never", NEVER), (True, "clear", CLEAR), (False, "not", NOT), (True, "tech", TECH)):
        m = rule.search(t)
        if m:
            return shown, name, m.group(0)
    return (True, "vague", "") if is_vague(t) else (False, "no match", "")


# A location counts as abroad only when it names another country. Anything unclear ("Remote") is shown.
COUNTRIES = {"canada", "uk", "united kingdom", "england", "scotland", "wales", "northern ireland", "ireland", "france", "germany", "spain", "portugal", "italy",
             "netherlands", "belgium", "luxembourg", "switzerland", "austria", "poland", "czechia", "czech republic", "hungary", "romania", "bulgaria", "greece",
             "malta", "denmark", "sweden", "norway", "finland", "estonia", "latvia", "lithuania", "ukraine", "serbia", "croatia", "slovakia", "slovenia",
             "türkiye", "turkey", "israel", "united arab emirates", "uae", "saudi arabia", "qatar", "egypt", "south africa", "nigeria", "kenya",
             "india", "pakistan", "bangladesh", "sri lanka", "china", "hong kong", "taiwan", "japan", "south korea", "korea", "singapore", "malaysia",
             "thailand", "vietnam", "philippines", "indonesia", "australia", "new zealand", "mexico", "brazil", "argentina", "chile", "colombia", "peru",
             "costa rica", "cayman islands", "london"}
ABROAD = COUNTRIES | {"ontario", "british columbia", "quebec", "québec", "alberta", "manitoba", "saskatchewan", "nova scotia", "new brunswick",
                      "on", "bc", "qc", "ab", "mb", "sk", "ns", "nb", "nl", "pei", "toronto", "vancouver", "montreal", "montréal", "ottawa", "calgary",
                      "waterloo", "bengaluru", "bangalore", "hyderabad", "mumbai", "pune", "tel aviv", "mexico city", "paris", "berlin", "munich",
                      "amsterdam", "zurich", "zürich", "sydney", "melbourne", "tokyo", "shanghai", "beijing"}
IN_USA = {"us", "usa", "u.s.", "united states", "america"} | set(STATES) | set(STATES.values())


def abroad(location):
    """Abroad when it names a foreign place and nothing in the USA ("Vancouver, WA" and "Paris, TX" are in the USA)."""
    loc = location.strip().casefold()
    if re.search(r"\+\d+$", loc):            # "Toronto, Canada +2": the other places are not listed
        return False
    parts = {p.strip() for p in re.split(r"[,()/&;]| - | – |\bor\b|\band\b|\bremote in\b", loc)}
    if parts & IN_USA:
        return False
    return bool(parts & ABROAD) or bool(re.match(r"remote in \S", loc))


def hidden_reason(job):
    """Why a job is not shown, or "" if it is shown."""
    if job["locations"] and all(abroad(l) for l in job["locations"]):
        return "Not in the USA"
    shown, rule, _ = check(job["title"])
    return "" if shown else {"never": "Unwanted role", "not": "Non-tech team", "no match": "No tech word in title"}[rule]
