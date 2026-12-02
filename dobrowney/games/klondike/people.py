"""People the party meets, and the stories they tell for the diary.

`real=True` people lived in the gold rush; their stories stick to what is known
about them. Everyone else is invented, based on the kinds of people who were there.
"""
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Person:
    key: str
    place: str
    name: str
    who: str
    story: str                  # for the diary (what we saw and heard)
    real: bool = False
    says: str = ""              # what they say to you, in their own words (spoken aloud)
    note: str = ""              # what they couldn't say themselves (shown, not spoken)


PEOPLE: dict[str, Person] = {p.key: p for p in [
    Person("clerk", "winnipeg", "Mr. Albert Fenwick", "an outfitter's clerk",
           "Mr. Fenwick has sold flour to a hundred gold-seekers this week. 'Buy "
           "more food than you think,' he says. 'The Mounties won't let anyone into "
           "the Yukon without a year's worth. They don't want people starving up "
           "there.'"),
    # on the train west and at its stops (#9)
    Person("conductor", "brandon", "Mr. Angus McLeod", "the train's conductor",
           "Mr. McLeod has worked on the Canadian Pacific Railway since it was finished in "
           "1885. Before the railway, crossing the prairies took weeks by ox cart; now it "
           "takes days. He warned us to watch out for swindlers on the train."),
    Person("homesteader", "brandon", "Mrs. Anna Hrynchuk", "a newcomer from Galicia",
           "Anna's family crossed the ocean from Galicia, in Austria-Hungary, for a "
           "homestead: 160 acres of land, almost free, for anyone who will farm it. "
           "'I don't need gold,' she says. 'Good soil is my gold.'"),
    Person("guide_seller", "regina", "Mr. Silas Crump", "who sells guidebooks on the platform",
           "Mr. Crump sells 'The Complete Guide to the Klondike' for a dollar. In 1897 many "
           "guidebooks were written by people who had never been north. Some of their "
           "advice was good, and some was nonsense."),
    Person("lunch", "medicine_hat", "Mrs. Edith Barrow", "who runs the station's lunch counter",
           "Mrs. Barrow sells sandwiches and coffee while the train takes on water. She told "
           "us that railway men drilling for water here found gas instead, and that the "
           "town's name may come from Saamis, a Blackfoot word for a medicine man's "
           "headdress."),
    Person("rancher", "calgary", "Nellie Dunn", "a rancher's daughter",
           "Nellie rides out to watch every train. Her brother left for the "
           "Klondike in the spring and hasn't written since. She asks us to look "
           "for a tall man named Ned with a red scarf."),
    Person("teamster", "ashcroft", "Joe Brierley", "a teamster with a mule team",
           "Joe has hauled freight on the Cariboo Road for twenty years. 'The trail "
           "north is no road,' he warns. 'Take good horses, and pray for grass.'"),
    Person("sailor", "vancouver", "Captain Ingrid Olsen", "a ship's captain",
           "Captain Olsen's steamer is so full that people sleep on the deck beside "
           "the horses. 'Everyone wants to go north,' she laughs. 'I've never been so "
           "busy, or so seasick.'"),
    Person("soapy", "skagway", "A friendly stranger", "a man in a black hat",
           "He shook hands with everyone and offered to 'help' us. A shopkeeper "
           "whispered that he works for Soapy Smith, the con man who runs Skagway. "
           "We kept our hands on our money."),
    Person("packer", "dyea", "A Tlingit packer", "who carries goods over the pass",
           "The Tlingit people have used this trail for trade for hundreds of years, "
           "long before the gold rush. The packer carries a hundred pounds up the "
           "pass, and charges by the pound. He climbs faster than any of us."),
    Person("mountie_wp", "white_pass", "Constable Burke", "of the North-West Mounted Police",
           "The constable checks our outfit and writes our names in his book. "
           "'Up here you're in Canada,' he says. 'We keep the law, and we keep "
           "people alive.'"),
    Person("martha", "chilkoot", "Martha Purdy", "a traveller from Chicago",
           "Martha climbed the Chilkoot in the summer of 1898 in a long skirt. Years "
           "later, as Martha Black, she became the second woman ever elected to "
           "Canada's Parliament.", real=True),
    Person("steele", "bennett", "Sam Steele", "Superintendent of the North-West Mounted Police",
           "After many boats were wrecked in Miles Canyon, Sam Steele made a rule: "
           "every boat needs a skilled pilot to run the rapids. He gave every boat a "
           "number, so the police would know if one went missing.", real=True),
    Person("pilot", "miles_canyon", "Ruth McKay", "a river pilot",
           "Ruth has steered more than fifty boats through the canyon. 'Keep to the "
           "middle, where the water humps up,' she says, 'and don't stop paddling.'"),
    Person("trader_h", "hootalinqua", "Pete Larue", "a woodcutter",
           "Pete cuts firewood for the steamboats. He has seen boats from Bennett and "
           "boats from Teslin, all racing to Dawson."),
    Person("five", "five_finger", "Two brothers from Quebec", "drying their goods",
           "Their boat tipped in the rapids and they lost half their flour. They're "
           "laughing anyway: 'At least we're not swimming any more!'"),
    Person("selkirk", "fort_selkirk", "Mrs. Annie Hutchins", "a missionary's wife",
           "Annie runs a small school for any children who stop here. She gives us "
           "fresh bread and asks us to send news from Dawson."),
    Person("london", "stewart_river", "Jack London", "a young sailor from California",
           "Jack spent the winter in a cabin near the Stewart River and caught "
           "scurvy. He tells stories about sled dogs and wolves. One day he will "
           "write a famous book about a dog named Buck: 'The Call of the Wild'.",
           real=True),
    Person("miner_q", "quesnel", "Old Hank Barlow", "a miner from the Cariboo gold rush",
           "Hank came for the Cariboo gold rush in the 1860s and never left. 'Every "
           "few years there's a new gold rush,' he says. 'Few get rich. The ones who "
           "sell the shovels always do.'"),
    Person("gitxsan", "hazelton", "A Gitxsan guide", "who knows the trails",
           "The Gitxsan have lived where the rivers meet for thousands of years. Our "
           "guide shows us which trails stay dry and where the horses can find grass."),
    Person("wrangell", "wrangell", "Mr. Chen Wei", "a cook on a riverboat",
           "Mr. Chen has cooked on the Stikine riverboats for three seasons. He says "
           "the river is fast and full of sandbars, and the boats sometimes have to "
           "be pulled off them with ropes."),
    Person("telegraph", "telegraph_creek", "Sarah Moody", "a storekeeper",
           "Sarah explains the town's name: thirty years ago men tried to build a "
           "telegraph line from America to Russia through here. Then a cable under "
           "the Atlantic Ocean was finished, and they gave up halfway."),
    Person("teslin", "teslin", "Two Swedish carpenters", "building boats",
           "They build boats for anyone who pays, and sing while they saw. They show "
           "us how to fill the cracks with pine pitch so the boat won't leak."),
    Person("merchant", "edmonton", "Mr. Harold Pike", "a merchant",
           "Mr. Pike says the All-Canadian route from Edmonton is the best way to the "
           "Klondike, 'no mountains, no Americans, no customs!' He also sells "
           "everything you need for it."),
    Person("scow", "athabasca_landing", "Marie Lavallee", "a Métis river guide",
           "Marie has steered scows down the Athabasca since she was a girl, like her "
           "father before her. She knows every rapid by name."),
    Person("hbc", "fort_smith", "Mr. Duncan Ross", "a Hudson's Bay Company clerk",
           "Mr. Ross has never seen so many strangers. 'Most of them don't know how "
           "far it is,' he says. 'The Klondike is still more than a thousand miles "
           "away.'"),
    Person("simpson", "fort_simpson", "A family of trappers", "selling furs",
           "They trap marten and beaver all winter and trade the furs here in the "
           "spring. They laugh at our city boots."),
    Person("gwichin", "fort_mcpherson", "A Gwich'in hunter", "who trades at the post",
           "The Gwich'in have lived in this land for thousands of years. The hunter "
           "shows us how to make snowshoes and warns us the winter here is long "
           "and dark."),
    Person("destruction", "wind_river", "Arthur and Tom Wheeler", "brothers from England",
           "They've been stuck here since the fall. They took their boat apart to "
           "build sleds, and they've named the camp 'Destruction City' for all the "
           "broken boats."),
    Person("priest", "peace_river", "Brother Louis", "a missionary",
           "He tells us the trail ahead is hundreds of miles of forest and swamp. "
           "He blesses our horses and gives us a sack of potatoes."),
    Person("stjohn", "fort_st_john", "A Dane-zaa hunter", "who trades at the post",
           "The Dane-zaa people have hunted moose and caribou here for generations. "
           "He trades us dried meat for tea and tobacco."),
    Person("nelson", "fort_nelson", "A lost prospector", "from Toronto",
           "He left Edmonton a year ago and is turning back. 'I've had enough of "
           "mosquitoes and muskeg,' he says. 'Good luck to you!'"),
    Person("pelly", "pelly_banks", "A lone trapper", "with three dogs",
           "He hasn't seen people in two months and talks all evening. His dogs "
           "like our food more than we do."),
    Person("jim", "dawson", "Skookum Jim", "a Tagish man",
           "In August 1896, Skookum Jim, his sister Kate Carmack, their nephew Dawson "
           "Charlie and George Carmack found gold on Rabbit Creek, soon renamed "
           "Bonanza Creek. Their find started the whole gold rush.", real=True),
    Person("isaac", "dawson", "Chief Isaac", "leader of the Hän people",
           "The Hän people fished for salmon here, where the Klondike River meets "
           "the Yukon, long before the gold seekers came. When the rush crowded "
           "the land, Chief Isaac moved his people a little way down the river, to "
           "Moosehide.", real=True),
    Person("belinda", "dawson", "Belinda Mulrooney", "a businesswoman",
           "Belinda brought cotton cloth and hot water bottles over the Chilkoot and sold "
           "them in Dawson for a fortune. Now she's building a hotel. 'Don't dig for "
           "gold,' she tells us. 'Sell things to the people who do!'", real=True),
]}


def people_at(place: str) -> list[Person]:
    return [p for p in PEOPLE.values() if p.place == place]


# In their own words: shown and spoken on the Talk screen (the story above is the diary's).
for _key, (_says, _note) in {
    'clerk': ("I've sold flour to a hundred gold-seekers this week! Buy more food than you think you need. The Mounties won't let anyone into the Yukon without a year's worth. They don't want people starving up there.",
        ''),
    'conductor': ("This railway was finished only twelve years ago, in 1885. Before that, crossing the prairies took weeks by ox cart. Now it takes days! And a word of warning. Watch out for swindlers on this train. They love gold-seekers with full pockets.",
        ''),
    'homesteader': ("We came all the way across the ocean from Galicia, for a hundred and sixty acres of land. The government gives it to anyone who will farm it! I don't need your gold. Good soil is my gold.",
        'Many families from Galicia, now part of Ukraine and Poland, came to farm the prairies in the 1890s.'),
    'guide_seller': ("Get your Complete Guide to the Klondike! Maps, advice, everything you need to know, only one dollar! Written by an expert. Well, by a man who knows an expert.",
        'Some of his advice is good, and some is nonsense.'),
    'lunch': ("Sandwiches! Hot coffee! The train stops for twenty minutes. Did you know, the railway men drilled for water here, and found gas instead? And people say the town's name comes from Saamis, the Blackfoot word for a medicine man's headdress.",
        ''),
    'rancher': ("I ride out to watch every train. My brother Ned left for the Klondike in the spring, and he hasn't written since. He's tall, and he wears a red scarf. If you see him, please tell him to write to his sister!",
        ''),
    'teamster': ("I've hauled freight on the Cariboo Road for twenty years, with my mules. Let me tell you, the trail north is no road. Take good horses, and pray for grass.",
        ''),
    'sailor': ("My steamer is so full that people sleep on the deck beside the horses! Everyone wants to go north. I've never been so busy, or so seasick.",
        ''),
    'soapy': ('Welcome to Skagway, friends! You look like smart folks. Let me help you with your money. I know a safe place to keep it, and a game where you can double it!',
        'A shopkeeper whispered that he works for Soapy Smith, the con man who runs Skagway. We kept our hands on our money.'),
    'packer': ('My people have used this trail for trade for hundreds of years, long before the gold rush. I can carry a hundred pounds up the pass. You pay me by the pound. Try to keep up!',
        'The packer is Tlingit. He climbs faster than any of us.'),
    'mountie_wp': ("Up here you're in Canada. I'll check your outfit and write your names in my book. We keep the law, and we keep people alive.",
        ''),
    'martha': ("I came all the way from Chicago. Everyone said a lady couldn't climb the Chilkoot in a long skirt. Well, here I am, climbing it!",
        "Martha climbed the pass in the summer of 1898. Years later, as Martha Black, she became the second woman ever elected to Canada's Parliament."),
    'steele': ('Too many boats have been smashed in Miles Canyon. So from now on, no boat runs the rapids without a skilled pilot. And every boat gets a number. If one goes missing, the police will know.',
        ''),
    'pilot': ("I've steered more than fifty boats through the canyon. Keep to the middle, where the water humps up, and don't stop paddling!",
        ''),
    'trader_h': ("I cut firewood for the steamboats. I've seen boats from Bennett and boats from Teslin, all racing each other to Dawson.",
        ''),
    'five': ("Our boat tipped over in the rapids, and we lost half our flour! But at least we're not swimming any more!",
        'Two brothers from Quebec, laughing as they dry their things.'),
    'selkirk': ('I run a little school here for any children who stop. Have some fresh bread! And please, send us news from Dawson.',
        ''),
    'london': ("I've spent the winter in a cabin near the Stewart River. My gums are sore, the start of scurvy, I think. But the sled dogs! And the wolves! One day I'm going to write stories about them.",
        'Jack London later wrote a famous book about a sled dog named Buck: The Call of the Wild.'),
    'miner_q': ("I came for the Cariboo gold rush back in the sixties, and I never left. Every few years there's a new gold rush. Few get rich. The ones who sell the shovels always do.",
        ''),
    'gitxsan': ("My people, the Gitxsan, have lived where these rivers meet for thousands of years. I'll show you which trails stay dry, and where your horses can find grass.",
        ''),
    'wrangell': ("I've cooked on the Stikine riverboats for three seasons. The river is fast and full of sandbars. Sometimes the boat gets stuck, and we have to pull it off with ropes!",
        ''),
    'telegraph': ('Do you know why this town is called Telegraph Creek? Thirty years ago, men tried to build a telegraph line from America to Russia, right through here. Then a cable under the Atlantic Ocean was finished first, and they gave up halfway!',
        ''),
    'teslin': ("We build boats for anyone who pays! Look, fill the cracks with pine pitch, like this, and your boat won't leak.",
        'Two Swedish carpenters, who sing while they saw.'),
    'merchant': ('The All-Canadian route from Edmonton is the best way to the Klondike. No mountains, no Americans, no customs! And I sell everything you need for it.',
        ''),
    'scow': ("I've steered scows down the Athabasca since I was a girl, like my father before me. I know every rapid by its name.",
        'Marie is a Métis river guide.'),
    'hbc': ("I've never seen so many strangers! Most of them don't know how far it is. The Klondike is still more than a thousand miles away.",
        ''),
    'simpson': ("We trap marten and beaver all winter, and trade the furs here in the spring. And look at your city boots! You'll want moccasins up here.",
        'A family of trappers. They laughed at our boots.'),
    'gwichin': ("My people, the Gwich'in, have lived in this land for thousands of years. Let me show you how to make snowshoes. The winter here is long, and dark.",
        ''),
    'destruction': ("We've been stuck here since the fall. We took our boat apart to build sleds. We call this place Destruction City, for all the broken boats!",
        'Arthur and Tom Wheeler, two brothers from England.'),
    'priest': ('The trail ahead is hundreds of miles of forest and swamp. Let me bless your horses. And here, take this sack of potatoes.',
        ''),
    'stjohn': ("My people, the Dane-zaa, have hunted moose and caribou here for generations. I'll trade you some dried meat for tea and tobacco.",
        ''),
    'nelson': ("I left Edmonton a year ago, and I'm going home. I've had enough of mosquitoes and muskeg! Good luck to you!",
        'A prospector from Toronto, turning back.'),
    'pelly': ("People! I haven't seen people in two months! Sit down, sit down, I have so much to tell you. Don't mind my dogs. They like your food more than you do.",
        ''),
    'jim': ('In August 1896, my sister Kate, our nephew Dawson Charlie, George Carmack and I found gold on Rabbit Creek. Now everyone calls it Bonanza Creek, and the whole world is coming here.',
        ''),
    'isaac': ('My people, the Hän, fished for salmon here, where the Klondike River meets the Yukon, long before the gold seekers came. Now the town has crowded our land. So we are moving a little way down the river, to Moosehide.',
        ''),
    'belinda': ("I carried cotton cloth and hot water bottles over the Chilkoot, and sold them in Dawson for a fortune. Now I'm building a hotel. Don't dig for gold. Sell things to the people who do!",
        ''),
}.items():
    PEOPLE[_key] = replace(PEOPLE[_key], says=_says, note=_note)
