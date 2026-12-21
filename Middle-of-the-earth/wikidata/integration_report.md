# Wikidata integration report

## Entity linking table

| Node | Label | QID | Wikidata label | Method | Note |
|---|---|---|---|---|---|
| Frodo Baggins | Character | Q177329 | Frodo Baggins | auto-universe | ambiguous: Q63882922 (Frodo Baggins) |
| Samwise Gamgee | Character | Q219473 | Samwise Gamgee | auto-universe |  |
| Merry Brandybuck | Character | Q219498 | Meriadoc Brandybuck | auto-universe |  |
| Pippin Took | Character | Q219493 | Peregrin Took | auto-universe |  |
| Bilbo Baggins | Character | Q185737 | Bilbo Baggins | auto-universe | ambiguous: Q63882909 (Bilbo Baggins) |
| Gandalf | Character | Q177499 | Gandalf | auto-universe |  |
| Aragorn | Character | Q180322 | Aragorn | auto-universe | ambiguous: Q2608783 (Aragorn I) |
| Boromir | Character | Q219504 | Boromir | auto-universe | ambiguous: Q11961984 (Boromir), Q3642707 (Boromir of Gondor), Q63882964 (Boromir) |
| Legolas | Character | Q213480 | Legolas | auto-universe | ambiguous: Q63882973 (Legolas Greenleaf) |
| Gimli | Character | Q206818 | Gimli | auto-universe | ambiguous: Q63882971 (Gimli) |
| Sauron | Character | Q2281 | Sauron | auto-universe |  |
| Elrond | Character | Q208426 | Elrond | auto-universe | ambiguous: Q218562 (Rivendell) |
| Arwen | Character | Q206018 | Arwen | auto-universe |  |
| Galadriel | Character | Q204274 | Galadriel | auto-universe |  |
| Celeborn | Character | Q719208 | Celeborn | auto-universe | ambiguous: Q5760069 (Celeborn) |
| Glorfindel | Character | Q753773 | Glorfindel | auto-universe | ambiguous: Q63882953 (Glorfindel) |
| Saruman | Character | Q216489 | Saruman | auto-universe |  |
| Gollum | Character | Q15007 | Gollum | auto-universe |  |
| Théoden | Character | Q308813 | Théoden | auto-universe |  |
| Éomer | Character | Q216605 | Éomer | auto-universe |  |
| Éowyn | Character | Q716565 | Éowyn | auto-universe |  |
| Faramir | Character | Q223468 | Faramir | auto-universe | ambiguous: Q23797196 (Faramir), Q12297499 (Faramir Took), Q10411421 (Faramir's defense of Osgiliath) |
| Denethor | Character | Q718380 | Denethor | auto-universe | ambiguous: Q1828562 (Denethor of Ossiriand), Q2716121 (Denethor I) |
| Gríma Wormtongue | Character | Q748450 | Gríma Wormtongue | auto-universe |  |
| Isildur | Character | Q206324 | Isildur | auto-universe | ambiguous: Q19852 (One Ring), Q3661298 (House of Isildur) |
| Elendil | Character | Q719736 | Elendil | auto-universe | ambiguous: Q2629612 (Tar-Elendil), Q3750696 (Elendilmir), Q5861632 (Faithful) |
| Arathorn II | Character | Q2068026 | Arathorn II | auto-universe |  |
| Gilraen | Character | Q2487902 | Gilraen | auto-universe |  |
| Eldarion | Character | Q1632303 | Eldarion | auto-universe |  |
| Rosie Cotton | Character | Q7476340 | Rose Cotton | auto-universe |  |
| Treebeard | Character | Q754477 | Treebeard | auto-universe | ambiguous: Q63882988 (Treebeard), Q13081639 (Treebeard's Hill) |
| Shelob | Character | Q1234661 | Shelob | auto-universe | ambiguous: Q2266196 (Cirith Ungol) |
| Balrog | Character | Q2249758 | Durin's Bane | manual | Granularity: a plain search finds the species Balrogs (Q716204), but our node is one individual, the Balrog of Moria; searched as "Durin's Bane" -> Q2249758. |
| Lord of the Nazgûl | Character | Q559524 | Witch-king of Angmar | auto-universe |  |
| Fellowship of the Ring | Group | Q2071479 | Fellowship of the Ring | auto-universe |  |
| Nazgûl | Group | Q308661 | Nazgûl | auto-universe |  |
| Rohirrim | Group | Q1798461 | Rohirrim | auto-universe |  |
| Ents | Group | Q6667893 | Ent | auto-universe (alt. search) |  |
| Uruk-hai | Group | Q7515806 | Uruk-hai | auto-universe | ambiguous: Q5839840 (Uruk-hai sword) |
| Rangers of the North | Group | Q2292830 | Rangers of the North | auto-universe |  |
| Three Hunters | Group | - |  | not linked | No Wikidata item for this group (the search only finds paintings) -> left unlinked. |
| Dead Men of Dunharrow | Group | Q2862943 | Dead Men of Dunharrow | auto-universe |  |
| Corsairs of Umbar | Group | Q5173143 | Corsairs of Umbar | auto-universe |  |
| The Shire | Place | Q218728 | The Shire | auto-universe |  |
| Rivendell | Place | Q218562 | Rivendell | auto-universe |  |
| Moria | Place | Q46854 | Moria | auto-universe (alt. search) | ambiguous: Q3932040 (Dwarf kingdom of the Dwarrowdelf) |
| Lothlórien | Place | Q308659 | Lothlórien | auto-universe |  |
| Mordor | Place | Q202886 | Mordor | auto-universe |  |
| Middle-earth | Place | Q79734 | Middle-earth | auto-universe | ambiguous: Q1621322 (Middle-earth man) |
| Gondor | Place | Q213586 | Gondor | auto-universe |  |
| Rohan | Place | Q220110 | Rohan | auto-universe |  |
| Arnor | Place | Q213223 | Arnor | auto-universe |  |
| Ithilien | Place | Q1752756 | Ithilien | auto-universe |  |
| Bree | Place | Q731638 | Bree | auto-universe (alt. search) |  |
| Edoras | Place | Q2069869 | Edoras | auto-universe |  |
| Minas Tirith | Place | Q308657 | Minas Tirith | auto-universe | ambiguous: Q2294726 (Minas Tirith), Q5770908 (Minas Tirith citadel), Q97197492 (Siege of Gondor) |
| Grey Havens | Place | Q1800282 | Grey Havens | auto-universe |  |
| Bag End | Place | Q1089103 | Bag-End | auto-universe |  |
| Isengard | Place | Q717079 | Isengard | auto-universe |  |
| Orthanc | Place | Q1781719 | Orthanc | auto-universe |  |
| Helm's Deep | Place | Q1641279 | Helm's Deep | auto-universe |  |
| Black Gate | Place | Q1995792 | Morannon | auto-universe |  |
| Cirith Ungol | Place | Q2266196 | Cirith Ungol | auto-universe | ambiguous: Q9088888 (Tower of Cirith Ungol) |
| Fangorn Forest | Place | Q1417506 | Fangorn | manual | Name clash: the search on "Fangorn" ranks Treebeard (Q754477) first, because Fangorn is also Treebeard's name; our node is the forest -> Q1417506. |
| Weathertop | Place | Q901288 | Weathertop | auto-universe |  |
| Amon Hen | Place | Q2396866 | Amon Hen | auto-universe |  |
| Emyn Muil | Place | Q2339170 | Emyn Muil | auto-universe |  |
| Dead Marshes | Place | Q513414 | Dead Marshes | auto-universe |  |
| Mount Doom | Place | Q982944 | Mount Doom | auto-universe |  |
| Undying Lands | Place | Q10380801 | Undying Lands | auto-universe |  |
| One Ring | Artifact | Q19852 | One Ring | auto-universe |  |
| Sting | Artifact | Q20152 | Sting | auto-universe (alt. search) |  |
| Narsil | Artifact | Q20149 | Narsil | auto-universe | ambiguous: Q14917772 (Andúril), Q746728 (Two Trees of Valinor) |
| Andúril | Artifact | Q14917772 | Andúril | auto-universe |  |
| Phial of Galadriel | Artifact | Q3744329 | Phial of Galadriel | auto-universe |  |
| Palantír | Artifact | Q724417 | Palantír | auto-universe | ambiguous: Q2339182 (Tar-Palantir) |
| Ring of Barahir | Artifact | Q2472094 | Ring of Barahir | auto-universe |  |
| War of the Ring | Event | Q1646073 | War of the Ring | auto-universe |  |
| Council of Elrond | Event | Q2631743 | the Council of Elrond | auto-universe (alt. search) |  |
| Battle of Helm's Deep | Event | Q1764229 | Battle of the Hornburg | auto-universe |  |
| Battle of the Pelennor Fields | Event | Q931519 | Battle of the Pelennor Fields | auto-universe |  |
| Battle of the Morannon | Event | Q2070581 | Battle of the Morannon | auto-universe |  |
| Scouring of the Shire | Event | - |  | not linked | Type mismatch: the only match, Q7762658, is a chapter of The Return of the King, not the event; linking it would import facts about a chapter -> left unlinked. |

## Relationships

| Status | Type | Count |
|---|---|---|
| added | ENEMY_OF | 25 |
| added | LIVES_IN | 5 |
| added | MARRIED_TO | 1 |
| added | PARENT_OF | 1 |
| added | POSSESSED | 3 |
| added | SIBLING_OF | 1 |
| added | WIELDS | 1 |
| confirmed | ATTENDED | 3 |
| confirmed | BEARS | 1 |
| confirmed | HEIR_OF | 1 |
| confirmed | KILLED | 3 |
| confirmed | LIVES_IN | 5 |
| confirmed | LOCATED_IN | 16 |
| confirmed | MARRIED_TO | 4 |
| confirmed | MEMBER_OF | 19 |
| confirmed | PARENT_OF | 7 |
| confirmed | PART_OF | 2 |
| confirmed | POSSESSED | 8 |
| confirmed | SISTER_OF | 1 |
| confirmed | TOOK_PLACE_IN | 3 |
| confirmed | WIELDS | 7 |
| new in Wikidata, not added (rule input) | FOUGHT_IN | 20 |
| new in Wikidata, not added (rule input) | LOCATED_IN | 4 |
| not integrated | P112 founder | 2 |
| not integrated | P1376 capital of | 2 |
| not integrated | P1416 affiliation | 1 |
| not integrated | P155 follows | 2 |
| not integrated | P156 followed by | 2 |
| not integrated | P17 country | 2 |
| not integrated | P170 creator | 2 |
| not integrated | P172 ethnic group | 7 |
| not integrated | P19 place of birth | 3 |
| not integrated | P20 place of death | 3 |
| not integrated | P27 country of citizenship | 11 |
| not integrated | P30 continent | 2 |
| not integrated | P31 instance of | 2 |
| not integrated | P3342 significant person | 2 |
| not integrated | P35 head of state | 2 |
| not integrated | P36 capital | 2 |
| not integrated | P3828 wears | 1 |
| not integrated | P461 opposite of | 2 |
| not integrated | P47 shares border with | 10 |
| not integrated | P495 country of origin | 1 |
| not integrated | P6 head of government | 1 |
| not integrated | P793 significant event | 1 |
| not integrated | P945 allegiance | 2 |
| rejected (domain/range) | LIVES_IN | 1 |
| rejected (domain/range) | POSSESSED | 3 |

## Detail

| Status | From | Type | To | Wikidata property |
|---|---|---|---|---|
| added | Aragorn | ENEMY_OF | Sauron | P7047 enemy |
| added | Arwen | ENEMY_OF | Sauron | P7047 enemy |
| added | Bilbo Baggins | ENEMY_OF | Gollum | P7047 enemy |
| added | Bilbo Baggins | LIVES_IN | Bag End | P551 residence |
| added | Bilbo Baggins | LIVES_IN | Rivendell | P551 residence |
| added | Bilbo Baggins | POSSESSED | Sting | P127 owned by |
| added | Boromir | ENEMY_OF | Sauron | P7047 enemy |
| added | Boromir | SIBLING_OF | Faramir | P3373 sibling |
| added | Celeborn | ENEMY_OF | Sauron | P7047 enemy |
| added | Denethor | ENEMY_OF | Sauron | P7047 enemy |
| added | Elendil | ENEMY_OF | Sauron | P7047 enemy |
| added | Elendil | PARENT_OF | Isildur | P22 father |
| added | Elrond | ENEMY_OF | Sauron | P7047 enemy |
| added | Faramir | ENEMY_OF | Sauron | P7047 enemy |
| added | Faramir | LIVES_IN | Ithilien | P551 residence |
| added | Faramir | MARRIED_TO | Éowyn | P26 spouse |
| added | Fellowship of the Ring | ENEMY_OF | Sauron | P7047 enemy |
| added | Frodo Baggins | ENEMY_OF | Gollum | P7047 enemy |
| added | Frodo Baggins | ENEMY_OF | Sauron | P7047 enemy |
| added | Galadriel | ENEMY_OF | Sauron | P7047 enemy |
| added | Gandalf | ENEMY_OF | Saruman | P7047 enemy |
| added | Gandalf | ENEMY_OF | Sauron | P7047 enemy |
| added | Gollum | ENEMY_OF | Samwise Gamgee | P7047 enemy |
| added | Isildur | ENEMY_OF | Sauron | P7047 enemy |
| added | Isildur | WIELDS | Narsil | P520 armament |
| added | Merry Brandybuck | ENEMY_OF | Sauron | P7047 enemy |
| added | Pippin Took | ENEMY_OF | Sauron | P7047 enemy |
| added | Samwise Gamgee | ENEMY_OF | Sauron | P7047 enemy |
| added | Samwise Gamgee | POSSESSED | Phial of Galadriel | P520 armament |
| added | Saruman | ENEMY_OF | Sauron | P7047 enemy |
| added | Saruman | ENEMY_OF | Théoden | P7047 enemy |
| added | Sauron | ENEMY_OF | Théoden | P7047 enemy |
| added | Sauron | ENEMY_OF | Éomer | P7047 enemy |
| added | Sauron | ENEMY_OF | Éowyn | P7047 enemy |
| added | Sauron | POSSESSED | One Ring | P127 owned by |
| added | Théoden | LIVES_IN | Edoras | P551 residence |
| added | Éomer | LIVES_IN | Edoras | P551 residence |
| confirmed | Aragorn | MARRIED_TO | Arwen | P26 spouse |
| confirmed | Aragorn | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Aragorn | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Aragorn | PARENT_OF | Eldarion | P22 father |
| confirmed | Aragorn | POSSESSED | Narsil | P520 armament |
| confirmed | Aragorn | POSSESSED | Ring of Barahir | P127 owned by |
| confirmed | Aragorn | WIELDS | Andúril | P127 owned by |
| confirmed | Aragorn | WIELDS | Andúril | P520 armament |
| confirmed | Arathorn II | MARRIED_TO | Gilraen | P26 spouse |
| confirmed | Arathorn II | PARENT_OF | Aragorn | P40 child |
| confirmed | Arnor | LOCATED_IN | Middle-earth | P527 has part(s) |
| confirmed | Arwen | LIVES_IN | Rivendell | P551 residence |
| confirmed | Arwen | PARENT_OF | Eldarion | P25 mother |
| confirmed | Balrog | LIVES_IN | Moria | P551 residence |
| confirmed | Battle of Helm's Deep | PART_OF | War of the Ring | P527 has part(s) |
| confirmed | Battle of Helm's Deep | TOOK_PLACE_IN | Helm's Deep | P276 location |
| confirmed | Battle of the Morannon | TOOK_PLACE_IN | Black Gate | P276 location |
| confirmed | Battle of the Pelennor Fields | PART_OF | War of the Ring | P527 has part(s) |
| confirmed | Bilbo Baggins | POSSESSED | One Ring | P127 owned by |
| confirmed | Boromir | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Boromir | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Celeborn | MARRIED_TO | Galadriel | P26 spouse |
| confirmed | Council of Elrond | TOOK_PLACE_IN | Rivendell | P276 location |
| confirmed | Denethor | PARENT_OF | Boromir | P22 father |
| confirmed | Denethor | PARENT_OF | Faramir | P22 father |
| confirmed | Edoras | LOCATED_IN | Rohan | P706 located in/on physical feature |
| confirmed | Elendil | WIELDS | Narsil | P127 owned by |
| confirmed | Elendil | WIELDS | Narsil | P520 armament |
| confirmed | Elrond | ATTENDED | Council of Elrond | P710 participant |
| confirmed | Elrond | LIVES_IN | Rivendell | P551 residence |
| confirmed | Elrond | PARENT_OF | Arwen | P40 child |
| confirmed | Frodo Baggins | ATTENDED | Council of Elrond | P710 participant |
| confirmed | Frodo Baggins | BEARS | One Ring | P127 owned by |
| confirmed | Frodo Baggins | HEIR_OF | Bilbo Baggins | P1038 relative |
| confirmed | Frodo Baggins | LIVES_IN | Bag End | P551 residence |
| confirmed | Frodo Baggins | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Frodo Baggins | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Frodo Baggins | POSSESSED | Phial of Galadriel | P127 owned by |
| confirmed | Frodo Baggins | WIELDS | Sting | P127 owned by |
| confirmed | Gandalf | ATTENDED | Council of Elrond | P710 participant |
| confirmed | Gandalf | KILLED | Balrog | P157 killed by |
| confirmed | Gandalf | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Gandalf | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Gilraen | PARENT_OF | Aragorn | P40 child |
| confirmed | Gimli | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Gimli | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Gollum | POSSESSED | One Ring | P127 owned by |
| confirmed | Gondor | LOCATED_IN | Middle-earth | P527 has part(s) |
| confirmed | Gondor | LOCATED_IN | Middle-earth | P706 located in/on physical feature |
| confirmed | Gríma Wormtongue | KILLED | Saruman | P157 killed by |
| confirmed | Isildur | POSSESSED | One Ring | P127 owned by |
| confirmed | Ithilien | LOCATED_IN | Gondor | P131 located in the administrative territorial entity |
| confirmed | Legolas | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Legolas | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Lord of the Nazgûl | MEMBER_OF | Nazgûl | P527 has part(s) |
| confirmed | Lothlórien | LOCATED_IN | Middle-earth | P706 located in/on physical feature |
| confirmed | Merry Brandybuck | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Merry Brandybuck | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Minas Tirith | LOCATED_IN | Gondor | P131 located in the administrative territorial entity |
| confirmed | Mordor | LOCATED_IN | Middle-earth | P527 has part(s) |
| confirmed | Moria | LOCATED_IN | Middle-earth | P706 located in/on physical feature |
| confirmed | Mount Doom | LOCATED_IN | Mordor | P527 has part(s) |
| confirmed | Mount Doom | LOCATED_IN | Mordor | P706 located in/on physical feature |
| confirmed | Orthanc | LOCATED_IN | Isengard | P361 part of |
| confirmed | Orthanc | LOCATED_IN | Isengard | P706 located in/on physical feature |
| confirmed | Pippin Took | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Pippin Took | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Rivendell | LOCATED_IN | Middle-earth | P706 located in/on physical feature |
| confirmed | Rohan | LOCATED_IN | Middle-earth | P527 has part(s) |
| confirmed | Rohan | LOCATED_IN | Middle-earth | P706 located in/on physical feature |
| confirmed | Samwise Gamgee | MARRIED_TO | Rosie Cotton | P26 spouse |
| confirmed | Samwise Gamgee | MEMBER_OF | Fellowship of the Ring | P463 member of |
| confirmed | Samwise Gamgee | MEMBER_OF | Fellowship of the Ring | P527 has part(s) |
| confirmed | Samwise Gamgee | POSSESSED | One Ring | P1830 owner of |
| confirmed | Samwise Gamgee | POSSESSED | One Ring | P520 armament |
| confirmed | Samwise Gamgee | WIELDS | Sting | P1830 owner of |
| confirmed | Samwise Gamgee | WIELDS | Sting | P520 armament |
| confirmed | Treebeard | LIVES_IN | Fangorn Forest | P551 residence |
| confirmed | Éowyn | KILLED | Lord of the Nazgûl | P157 killed by |
| confirmed | Éowyn | SISTER_OF | Éomer | P3373 sibling |
| rejected (domain/range) | Bilbo Baggins | POSSESSED | Bag End | P127 owned by |
| rejected (domain/range) | Frodo Baggins | POSSESSED | Bag End | P127 owned by |
| rejected (domain/range) | Rohirrim | LIVES_IN | Rohan | P551 residence |
| rejected (domain/range) | Samwise Gamgee | POSSESSED | Bag End | P127 owned by |

## Enrichment by linked node

Fields count populated wd_ properties, excluding the linking QID. Edges count incident relationships with source wikidata. Confirmations use the stored graph type. A mapped Wikidata property may support a broader or narrower concept than the stored type.

| Node | QID | Fields | Edges | Total |
|---|---|---:|---:|---:|
| Amon Hen | Q2396866 | 3 | 1 | 4 |
| Andúril | Q14917772 | 4 | 1 | 5 |
| Aragorn | Q180322 | 5 | 4 | 9 |
| Arathorn II | Q2068026 | 5 | 2 | 7 |
| Arnor | Q213223 | 4 | 3 | 7 |
| Arwen | Q206018 | 5 | 3 | 8 |
| Bag End | Q1089103 | 3 | 3 | 6 |
| Balrog | Q2249758 | 5 | 1 | 6 |
| Battle of Helm's Deep | Q1764229 | 4 | 1 | 5 |
| Battle of the Morannon | Q2070581 | 3 | 0 | 3 |
| Battle of the Pelennor Fields | Q931519 | 4 | 0 | 4 |
| Bilbo Baggins | Q185737 | 5 | 7 | 12 |
| Black Gate | Q1995792 | 4 | 1 | 5 |
| Boromir | Q219504 | 4 | 3 | 7 |
| Bree | Q731638 | 3 | 1 | 4 |
| Celeborn | Q719208 | 4 | 3 | 7 |
| Cirith Ungol | Q2266196 | 4 | 1 | 5 |
| Corsairs of Umbar | Q5173143 | 3 | 0 | 3 |
| Council of Elrond | Q2631743 | 4 | 0 | 4 |
| Dead Marshes | Q513414 | 3 | 0 | 3 |
| Dead Men of Dunharrow | Q2862943 | 2 | 1 | 3 |
| Denethor | Q718380 | 5 | 3 | 8 |
| Edoras | Q2069869 | 3 | 4 | 7 |
| Eldarion | Q1632303 | 4 | 1 | 5 |
| Elendil | Q719736 | 5 | 4 | 9 |
| Elrond | Q208426 | 4 | 6 | 10 |
| Emyn Muil | Q2339170 | 3 | 0 | 3 |
| Ents | Q6667893 | 3 | 0 | 3 |
| Fangorn Forest | Q1417506 | 3 | 1 | 4 |
| Faramir | Q223468 | 4 | 6 | 10 |
| Fellowship of the Ring | Q2071479 | 4 | 2 | 6 |
| Frodo Baggins | Q177329 | 4 | 4 | 8 |
| Galadriel | Q204274 | 4 | 4 | 8 |
| Gandalf | Q177499 | 5 | 5 | 10 |
| Gilraen | Q2487902 | 4 | 1 | 5 |
| Gimli | Q206818 | 4 | 2 | 6 |
| Glorfindel | Q753773 | 4 | 2 | 6 |
| Gollum | Q15007 | 5 | 5 | 10 |
| Gondor | Q213586 | 3 | 4 | 7 |
| Grey Havens | Q1800282 | 4 | 2 | 6 |
| Gríma Wormtongue | Q748450 | 5 | 1 | 6 |
| Helm's Deep | Q1641279 | 3 | 1 | 4 |
| Isengard | Q717079 | 3 | 1 | 4 |
| Isildur | Q206324 | 4 | 6 | 10 |
| Ithilien | Q1752756 | 3 | 2 | 5 |
| Legolas | Q213480 | 5 | 1 | 6 |
| Lord of the Nazgûl | Q559524 | 5 | 2 | 7 |
| Lothlórien | Q308659 | 4 | 2 | 6 |
| Merry Brandybuck | Q219498 | 5 | 3 | 8 |
| Middle-earth | Q79734 | 4 | 5 | 9 |
| Minas Tirith | Q308657 | 4 | 2 | 6 |
| Mordor | Q202886 | 4 | 1 | 5 |
| Moria | Q46854 | 4 | 2 | 6 |
| Mount Doom | Q982944 | 4 | 2 | 6 |
| Narsil | Q20149 | 3 | 2 | 5 |
| Nazgûl | Q308661 | 4 | 1 | 5 |
| One Ring | Q19852 | 4 | 4 | 8 |
| Orthanc | Q1781719 | 3 | 1 | 4 |
| Palantír | Q724417 | 3 | 1 | 4 |
| Phial of Galadriel | Q3744329 | 4 | 1 | 5 |
| Pippin Took | Q219493 | 5 | 3 | 8 |
| Rangers of the North | Q2292830 | 3 | 0 | 3 |
| Ring of Barahir | Q2472094 | 4 | 2 | 6 |
| Rivendell | Q218562 | 4 | 3 | 7 |
| Rohan | Q220110 | 4 | 2 | 6 |
| Rohirrim | Q1798461 | 4 | 3 | 7 |
| Rosie Cotton | Q7476340 | 5 | 1 | 6 |
| Samwise Gamgee | Q219473 | 5 | 4 | 9 |
| Saruman | Q216489 | 5 | 6 | 11 |
| Sauron | Q2281 | 5 | 26 | 31 |
| Shelob | Q1234661 | 4 | 1 | 5 |
| Sting | Q20152 | 3 | 3 | 6 |
| The Shire | Q218728 | 4 | 3 | 7 |
| Théoden | Q308813 | 5 | 5 | 10 |
| Treebeard | Q754477 | 5 | 1 | 6 |
| Undying Lands | Q10380801 | 2 | 0 | 2 |
| Uruk-hai | Q7515806 | 3 | 0 | 3 |
| War of the Ring | Q1646073 | 3 | 1 | 4 |
| Weathertop | Q901288 | 4 | 4 | 8 |
| Éomer | Q216605 | 5 | 4 | 9 |
| Éowyn | Q716565 | 5 | 4 | 9 |
