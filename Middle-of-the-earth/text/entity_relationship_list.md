# Entity / relationship list

Extracted from `source_texts.md`. Source tags:
[F] = *The Fellowship of the Ring*, [C] = *Company of the Ring*, [T] = *The Two Towers*, [R] = *The Return of the King*, [A] = *Aragorn*.

Nodes: 83 (18 from Assignment 4, 65 new). Relationships: 181 (Assignment 4 had 23).

## Labels and properties

| Label | Nodes | Properties |
|---|---|---|
| Character | 34 | name, race, alias, title |
| Group | 9 | name, size, alias |
| Place | 27 | name, type, category |
| Artifact | 7 | name, type, alias, category |
| Event | 6 | name, type, category |

`race` (Character) and `category` (Place, Artifact, Event) are plain properties in the LPG. They only become classes in the ontology: Hobbit, Man, Elf, Dwarf, Wizard, Ent under Character; Realm, Settlement, Stronghold, NaturalPlace under Place; Weapon under Artifact; Battle under Event. A node without a value (-) is an instance of the top class.

† = not stated word for word in the texts, only implied by them or general knowledge of the books.

## Nodes

### Character (34)

| # | name | race | other properties | source | new |
|---|---|---|---|---|---|
| 1 | Frodo Baggins | Hobbit | - | F, C, T, R, A |  |
| 2 | Samwise Gamgee | Hobbit | - | F, C, T, R, A |  |
| 3 | Merry Brandybuck | Hobbit | - | F, C, T, R, A |  |
| 4 | Pippin Took | Hobbit | - | F, C, T, R, A |  |
| 5 | Bilbo Baggins | Hobbit | - | F, R, A |  |
| 6 | Gandalf | Wizard | - | F, C, T, R, A |  |
| 7 | Aragorn | Man | alias: Strider, title: King of Arnor and Gondor | F, C, T, R, A |  |
| 8 | Boromir | Man | - | F, C, T |  |
| 9 | Legolas | Elf | - | F, C, T, R, A |  |
| 10 | Gimli | Dwarf | - | F, C, T, R, A |  |
| 11 | Sauron | - | title: Dark Lord | F, C, T, R, A |  |
| 12 | Elrond | Elf † | - | F, C, R, A | yes |
| 13 | Arwen | Elf | - | R, A | yes |
| 14 | Galadriel | Elf † | title: Lady | F, R, A | yes |
| 15 | Celeborn | Elf † | - | F, R | yes |
| 16 | Glorfindel | Elf | - | F | yes |
| 17 | Saruman | Wizard | alias: Sharkey | F, T, R, A | yes |
| 18 | Gollum | - | alias: Sméagol | F, T, R, A | yes |
| 19 | Théoden | Man † | title: King of Rohan | T, R, A | yes |
| 20 | Éomer | Man † | title: King of Rohan (after Théoden) | T, R | yes |
| 21 | Éowyn | Man † | - | R | yes |
| 22 | Faramir | Man † | title: Steward of Gondor and Prince of Ithilien | T, R, A | yes |
| 23 | Denethor | Man † | title: Steward of Gondor | R, A | yes |
| 24 | Gríma Wormtongue | - | - | T, R | yes |
| 25 | Isildur | Man † | title: King of Arnor and Gondor | F, A | yes |
| 26 | Elendil | Man † | - | A | yes |
| 27 | Arathorn II | Man † | - | A | yes |
| 28 | Gilraen | Man † | - | A | yes |
| 29 | Eldarion | - | - | A | yes |
| 30 | Rosie Cotton | Hobbit † | - | R | yes |
| 31 | Treebeard | Ent | - | T, R | yes |
| 32 | Shelob | - | title: great spider | T | yes |
| 33 | Balrog | - | title: ancient fire demon | F, C, T, A | yes |
| 34 | Lord of the Nazgûl | Man | - | R | yes |

### Group (9)

| # | name | other properties | source | new |
|---|---|---|---|---|
| 1 | Fellowship of the Ring | size: 9, alias: Nine Walkers | F, C, T, A |  |
| 2 | Nazgûl | size: 9, alias: Black Riders | F, C, R, A | yes |
| 3 | Rohirrim | alias: Riders of Rohan | T, R, A | yes |
| 4 | Ents | - | T, A | yes |
| 5 | Uruk-hai | - | T | yes |
| 6 | Rangers of the North | alias: Dúnedain | R, A | yes |
| 7 | Three Hunters | size: 3 | A | yes |
| 8 | Dead Men of Dunharrow | alias: Army of the Dead | R, A | yes |
| 9 | Corsairs of Umbar | - | R, A | yes |

### Place (27)

| # | name | category | other properties | source | new |
|---|---|---|---|---|---|
| 1 | The Shire | Realm | type: region | F, R, A |  |
| 2 | Rivendell | Settlement | type: Elven sanctuary | F, C, A |  |
| 3 | Moria | - | type: mines | F, C, T, A |  |
| 4 | Lothlórien | NaturalPlace | type: Elven forest | F, C, T, A |  |
| 5 | Mordor | Realm | type: land | F, C, T, R, A |  |
| 6 | Middle-earth | - | type: world | F, C, T, R, A | yes |
| 7 | Gondor | Realm | type: kingdom | T, R, A | yes |
| 8 | Rohan | Realm | type: kingdom | T, R, A | yes |
| 9 | Arnor | Realm | type: kingdom | R, A | yes |
| 10 | Ithilien | Realm | type: land | T, R | yes |
| 11 | Bree | Settlement | type: village | F, A | yes |
| 12 | Edoras | Settlement | type: capital | T, A | yes |
| 13 | Minas Tirith | Settlement | type: city | T, R, A | yes |
| 14 | Grey Havens | Settlement † | type: harbour † | R | yes |
| 15 | Bag End | - | type: home | R | yes |
| 16 | Isengard | Stronghold | type: stronghold | T | yes |
| 17 | Orthanc | Stronghold | type: tower | T | yes |
| 18 | Helm's Deep | Stronghold | type: fortress | T, A | yes |
| 19 | Black Gate | Stronghold | type: gate | T, R, A | yes |
| 20 | Cirith Ungol | NaturalPlace | type: pass | T, R | yes |
| 21 | Fangorn Forest | NaturalPlace | type: forest | T, A | yes |
| 22 | Weathertop | NaturalPlace | type: hill | F | yes |
| 23 | Amon Hen | NaturalPlace | type: hill | F | yes |
| 24 | Emyn Muil | NaturalPlace | type: hills | T | yes |
| 25 | Dead Marshes | NaturalPlace | type: marsh | T, A | yes |
| 26 | Mount Doom | NaturalPlace | type: mountain † | F, C, A | yes |
| 27 | Undying Lands | - | type: land over the Sea | R | yes |

### Artifact (7)

| # | name | category | other properties | source | new |
|---|---|---|---|---|---|
| 1 | One Ring | - | type: Ring of Power | F, C, T, R, A |  |
| 2 | Sting | Weapon | type: sword | T | yes |
| 3 | Narsil | Weapon | type: sword | A | yes |
| 4 | Andúril | Weapon | type: sword, alias: Flame of the West | A | yes |
| 5 | Phial of Galadriel | - | type: phial of light | T | yes |
| 6 | Palantír | - | type: seeing-stone | T, A | yes |
| 7 | Ring of Barahir | - | type: heirloom ring | A | yes |

### Event (6)

| # | name | category | other properties | source | new |
|---|---|---|---|---|---|
| 1 | War of the Ring | - | type: war | R, A | yes |
| 2 | Council of Elrond | - | type: council | F | yes |
| 3 | Battle of Helm's Deep | Battle | type: battle | A | yes |
| 4 | Battle of the Pelennor Fields | Battle | type: battle | R, A | yes |
| 5 | Battle of the Morannon | Battle | type: battle | R, A | yes |
| 6 | Scouring of the Shire | - | type: rebellion | R | yes |

## Relationships

Total: 181 explicit relationships, 36 types. Inferred relationships (`inferred: true`) are not listed here.

Changed from Assignment 4: the direct steps The Shire -> Rivendell and Lothlórien -> Mordor are replaced by the detailed route of the quest, and the One Ring is FORGED_IN Mount Doom (which is LOCATED_IN Mordor) instead of Mordor.

### Types

| Type | Count | From -> to |
|---|---|---|
| LOCATED_IN | 18 | Place -> Place |
| MEMBER_OF | 18 | Character -> Group |
| FOUGHT_IN | 16 | Character -> Event, Group -> Event |
| ROUTE_TO | 13 | Place -> Place |
| LIVES_IN | 12 | Character -> Place |
| RULES | 10 | Character -> Place |
| POSSESSED | 8 | Character -> Artifact |
| PARENT_OF | 7 | Character -> Character |
| CAPTURED | 6 | Character -> Character, Group -> Character |
| LEADS | 6 | Character -> Group |
| SERVES | 5 | Character -> Character, Group -> Character |
| TOOK_PLACE_IN | 5 | Event -> Place |
| ATTENDED | 4 | Character -> Event |
| FOUGHT_AGAINST | 4 | Character -> Group, Group -> Group |
| HEALED | 4 | Character -> Character |
| MARRIED_TO | 4 | Character -> Character |
| USED | 4 | Character -> Artifact |
| WIELDS | 4 | Character -> Artifact |
| BEFRIENDED | 3 | Character -> Character |
| KILLED | 3 | Character -> Character |
| PART_OF | 3 | Event -> Event |
| SAILED_TO | 3 | Character -> Place |
| SUCCEEDED_BY | 3 | Character -> Character |
| DESCENDANT_OF | 2 | Character -> Character |
| HEIR_OF | 2 | Character -> Character |
| HELPED | 2 | Character -> Character |
| TRIED_TO_TAKE | 2 | Character -> Artifact |
| WOUNDED | 2 | Character -> Character |
| BEARS | 1 | Character -> Artifact |
| CREATED | 1 | Character -> Artifact |
| ENGAGED_TO | 1 | Character -> Character |
| FORGED_IN | 1 | Artifact -> Place |
| GARDENER_OF | 1 | Character -> Character |
| NIECE_OF | 1 | Character -> Character |
| REFORGED_INTO | 1 | Artifact -> Artifact |
| SISTER_OF | 1 | Character -> Character |

### Membership and leadership (24)

1. Frodo Baggins -- MEMBER_OF --> Fellowship of the Ring [F, C]
2. Samwise Gamgee -- MEMBER_OF --> Fellowship of the Ring [F, C]
3. Merry Brandybuck -- MEMBER_OF --> Fellowship of the Ring [F, C]
4. Pippin Took -- MEMBER_OF --> Fellowship of the Ring [F, C]
5. Gandalf -- MEMBER_OF --> Fellowship of the Ring [F, C]
6. Aragorn -- MEMBER_OF --> Fellowship of the Ring [F, C]
7. Boromir -- MEMBER_OF --> Fellowship of the Ring [F, C]
8. Legolas -- MEMBER_OF --> Fellowship of the Ring [F, C]
9. Gimli -- MEMBER_OF --> Fellowship of the Ring [F, C]
10. Aragorn -- MEMBER_OF --> Three Hunters [A]
11. Legolas -- MEMBER_OF --> Three Hunters [A]
12. Gimli -- MEMBER_OF --> Three Hunters [A]
13. Éomer -- MEMBER_OF --> Rohirrim [T]
14. Éowyn -- MEMBER_OF --> Rohirrim [R]
15. Théoden -- MEMBER_OF --> Rohirrim [R] †
16. Aragorn -- MEMBER_OF --> Rangers of the North [A]
17. Treebeard -- MEMBER_OF --> Ents [T]
18. Lord of the Nazgûl -- MEMBER_OF --> Nazgûl [R]
19. Gandalf -- LEADS {period: 'until Moria'} --> Fellowship of the Ring [C]
20. Aragorn -- LEADS {period: 'after Moria'} --> Fellowship of the Ring [C, A]
21. Théoden -- LEADS --> Rohirrim [R]
22. Éomer -- LEADS --> Rohirrim [T]
23. Aragorn -- LEADS --> Rangers of the North [A]
24. Lord of the Nazgûl -- LEADS --> Nazgûl [F, R]

### Family and succession (21)

25. Arathorn II -- PARENT_OF --> Aragorn [A]
26. Gilraen -- PARENT_OF --> Aragorn [A]
27. Aragorn -- PARENT_OF --> Eldarion [A]
28. Arwen -- PARENT_OF --> Eldarion [A] †
29. Elrond -- PARENT_OF --> Arwen [R, A]
30. Denethor -- PARENT_OF --> Faramir [R]
31. Denethor -- PARENT_OF --> Boromir [F, T, R] †
32. Aragorn -- DESCENDANT_OF --> Isildur [A]
33. Arwen -- DESCENDANT_OF --> Galadriel [A]
34. Éowyn -- SISTER_OF --> Éomer [R]
35. Éowyn -- NIECE_OF --> Théoden [R]
36. Aragorn -- MARRIED_TO --> Arwen [R, A]
37. Samwise Gamgee -- MARRIED_TO --> Rosie Cotton [R]
38. Arathorn II -- MARRIED_TO --> Gilraen [A]
39. Celeborn -- MARRIED_TO --> Galadriel [F]
40. Éowyn -- ENGAGED_TO --> Faramir [R]
41. Frodo Baggins -- HEIR_OF --> Bilbo Baggins [F, A]
42. Aragorn -- HEIR_OF --> Isildur [F, A]
43. Théoden -- SUCCEEDED_BY --> Éomer [R]
44. Denethor -- SUCCEEDED_BY --> Faramir [R]
45. Aragorn -- SUCCEEDED_BY --> Eldarion [A]

### Personal ties (15)

46. Samwise Gamgee -- GARDENER_OF --> Frodo Baggins [F, A]
47. Treebeard -- BEFRIENDED --> Merry Brandybuck [T]
48. Treebeard -- BEFRIENDED --> Pippin Took [T]
49. Aragorn -- BEFRIENDED --> Gandalf [A]
50. Glorfindel -- HELPED --> Frodo Baggins [F]
51. Merry Brandybuck -- HELPED --> Éowyn [R]
52. Aragorn -- HEALED --> Frodo Baggins [F]
53. Aragorn -- HEALED --> Faramir [R, A]
54. Aragorn -- HEALED --> Éowyn [R]
55. Aragorn -- HEALED --> Merry Brandybuck [R]
56. Nazgûl -- SERVES --> Sauron [F, A]
57. Uruk-hai -- SERVES --> Saruman [T]
58. Gríma Wormtongue -- SERVES --> Saruman [T]
59. Gollum -- SERVES --> Frodo Baggins [T]
60. Dead Men of Dunharrow -- SERVES --> Aragorn [A]

### Conflict (15)

61. Gandalf -- KILLED --> Balrog [T]
62. Éowyn -- KILLED --> Lord of the Nazgûl [R]
63. Gríma Wormtongue -- KILLED --> Saruman [R]
64. Lord of the Nazgûl -- WOUNDED --> Frodo Baggins [F]
65. Samwise Gamgee -- WOUNDED --> Shelob [T]
66. Uruk-hai -- CAPTURED --> Merry Brandybuck [T]
67. Uruk-hai -- CAPTURED --> Pippin Took [T]
68. Saruman -- CAPTURED --> Gandalf [F]
69. Faramir -- CAPTURED --> Frodo Baggins [T]
70. Faramir -- CAPTURED --> Samwise Gamgee [T]
71. Aragorn -- CAPTURED --> Gollum [A]
72. Uruk-hai -- FOUGHT_AGAINST --> Fellowship of the Ring [T]
73. Boromir -- FOUGHT_AGAINST --> Uruk-hai [T]
74. Aragorn -- FOUGHT_AGAINST --> Corsairs of Umbar [A]
75. Dead Men of Dunharrow -- FOUGHT_AGAINST --> Corsairs of Umbar [R, A]

### Artifacts (22)

76. Sauron -- CREATED --> One Ring [C, R]
77. One Ring -- FORGED_IN --> Mount Doom [F]
78. Isildur -- POSSESSED --> One Ring [F]
79. Gollum -- POSSESSED --> One Ring [F, A]
80. Bilbo Baggins -- POSSESSED --> One Ring [F]
81. Samwise Gamgee -- POSSESSED --> One Ring [T]
82. Frodo Baggins -- BEARS --> One Ring [F, C]
83. Boromir -- TRIED_TO_TAKE --> One Ring [F, C]
84. Gollum -- TRIED_TO_TAKE --> One Ring [R]
85. Frodo Baggins -- POSSESSED --> Phial of Galadriel [T]
86. Aragorn -- POSSESSED --> Narsil [A]
87. Aragorn -- POSSESSED --> Ring of Barahir [A]
88. Arwen -- POSSESSED --> Ring of Barahir [A]
89. Frodo Baggins -- WIELDS --> Sting [T]
90. Samwise Gamgee -- WIELDS --> Sting [T]
91. Elendil -- WIELDS --> Narsil [A]
92. Aragorn -- WIELDS --> Andúril [A]
93. Narsil -- REFORGED_INTO --> Andúril [A]
94. Saruman -- USED --> Palantír [T]
95. Sauron -- USED --> Palantír [T]
96. Pippin Took -- USED --> Palantír [T]
97. Aragorn -- USED --> Palantír [A]

### Rule and residence (22)

98. Sauron -- RULES --> Mordor [C] †
99. Saruman -- RULES --> Isengard [T]
100. Théoden -- RULES --> Rohan [T]
101. Éomer -- RULES --> Rohan [R]
102. Denethor -- RULES --> Gondor [A]
103. Aragorn -- RULES --> Gondor [R, A]
104. Aragorn -- RULES --> Arnor [R, A]
105. Isildur -- RULES --> Gondor [A]
106. Isildur -- RULES --> Arnor [A]
107. Faramir -- RULES --> Ithilien [R]
108. Frodo Baggins -- LIVES_IN --> The Shire [F]
109. Bilbo Baggins -- LIVES_IN --> The Shire [F]
110. Samwise Gamgee -- LIVES_IN --> The Shire [R]
111. Merry Brandybuck -- LIVES_IN --> The Shire [R]
112. Pippin Took -- LIVES_IN --> The Shire [R]
113. Frodo Baggins -- LIVES_IN --> Bag End [R]
114. Elrond -- LIVES_IN --> Rivendell [F, A]
115. Arwen -- LIVES_IN --> Rivendell [A]
116. Galadriel -- LIVES_IN --> Lothlórien [F]
117. Treebeard -- LIVES_IN --> Fangorn Forest [T]
118. Shelob -- LIVES_IN --> Cirith Ungol [T]
119. Balrog -- LIVES_IN --> Moria [F]

### Geography (34)

120. Orthanc -- LOCATED_IN --> Isengard [T]
121. Edoras -- LOCATED_IN --> Rohan [T, A]
122. Helm's Deep -- LOCATED_IN --> Rohan [T] †
123. Minas Tirith -- LOCATED_IN --> Gondor [T, A]
124. Ithilien -- LOCATED_IN --> Gondor [R] †
125. Bag End -- LOCATED_IN --> The Shire [R]
126. Mount Doom -- LOCATED_IN --> Mordor [F, A]
127. Black Gate -- LOCATED_IN --> Mordor [T, A]
128. Cirith Ungol -- LOCATED_IN --> Mordor [T] †
129. The Shire -- LOCATED_IN --> Middle-earth [F] †
130. Rivendell -- LOCATED_IN --> Middle-earth [A]
131. Moria -- LOCATED_IN --> Middle-earth [F] †
132. Lothlórien -- LOCATED_IN --> Middle-earth [A] †
133. Mordor -- LOCATED_IN --> Middle-earth [F] †
134. Gondor -- LOCATED_IN --> Middle-earth [R]
135. Rohan -- LOCATED_IN --> Middle-earth [R]
136. Arnor -- LOCATED_IN --> Middle-earth [A] †
137. Isengard -- LOCATED_IN --> Middle-earth [T] †
138. The Shire -- ROUTE_TO {journey: 'Quest of the Ring', order: 1} --> Bree [F]
139. Bree -- ROUTE_TO {journey: 'Quest of the Ring', order: 2} --> Weathertop [F]
140. Weathertop -- ROUTE_TO {journey: 'Quest of the Ring', order: 3} --> Rivendell [F]
141. Rivendell -- ROUTE_TO {journey: 'Quest of the Ring', order: 4} --> Moria [F, C]
142. Moria -- ROUTE_TO {journey: 'Quest of the Ring', order: 5} --> Lothlórien [F, C]
143. Lothlórien -- ROUTE_TO {journey: 'Quest of the Ring', order: 6} --> Amon Hen [F]
144. Amon Hen -- ROUTE_TO {journey: 'Quest of the Ring', order: 7} --> Emyn Muil [F, T] †
145. Emyn Muil -- ROUTE_TO {journey: 'Quest of the Ring', order: 8} --> Dead Marshes [T]
146. Dead Marshes -- ROUTE_TO {journey: 'Quest of the Ring', order: 9} --> Black Gate [T]
147. Black Gate -- ROUTE_TO {journey: 'Quest of the Ring', order: 10} --> Ithilien [T]
148. Ithilien -- ROUTE_TO {journey: 'Quest of the Ring', order: 11} --> Cirith Ungol [T]
149. Cirith Ungol -- ROUTE_TO {journey: 'Quest of the Ring', order: 12} --> Mount Doom [R]
150. Grey Havens -- ROUTE_TO {journey: 'Last voyage', order: 1} --> Undying Lands [R]
151. Frodo Baggins -- SAILED_TO --> Undying Lands [R]
152. Bilbo Baggins -- SAILED_TO --> Undying Lands [R]
153. Gandalf -- SAILED_TO --> Undying Lands [R]

### Events (28)

154. Elrond -- ATTENDED --> Council of Elrond [F] †
155. Gandalf -- ATTENDED --> Council of Elrond [F]
156. Frodo Baggins -- ATTENDED --> Council of Elrond [F]
157. Aragorn -- ATTENDED --> Council of Elrond [F]
158. Aragorn -- FOUGHT_IN --> Battle of Helm's Deep [A]
159. Théoden -- FOUGHT_IN --> Battle of Helm's Deep [T]
160. Gandalf -- FOUGHT_IN --> Battle of Helm's Deep [T]
161. Rohirrim -- FOUGHT_IN --> Battle of Helm's Deep [T]
162. Aragorn -- FOUGHT_IN --> Battle of the Pelennor Fields [R, A]
163. Théoden -- FOUGHT_IN --> Battle of the Pelennor Fields [R]
164. Éowyn -- FOUGHT_IN --> Battle of the Pelennor Fields [R]
165. Merry Brandybuck -- FOUGHT_IN --> Battle of the Pelennor Fields [R]
166. Lord of the Nazgûl -- FOUGHT_IN --> Battle of the Pelennor Fields [R]
167. Rohirrim -- FOUGHT_IN --> Battle of the Pelennor Fields [R]
168. Aragorn -- FOUGHT_IN --> Battle of the Morannon [R, A]
169. Merry Brandybuck -- FOUGHT_IN --> Scouring of the Shire [R]
170. Pippin Took -- FOUGHT_IN --> Scouring of the Shire [R]
171. Samwise Gamgee -- FOUGHT_IN --> Scouring of the Shire [R]
172. Frodo Baggins -- FOUGHT_IN --> Scouring of the Shire [R]
173. Saruman -- FOUGHT_IN --> Scouring of the Shire [R]
174. Council of Elrond -- TOOK_PLACE_IN --> Rivendell [C]
175. Battle of Helm's Deep -- TOOK_PLACE_IN --> Helm's Deep [T, A]
176. Battle of the Pelennor Fields -- TOOK_PLACE_IN --> Minas Tirith [R, A]
177. Battle of the Morannon -- TOOK_PLACE_IN --> Black Gate [R, A]
178. Scouring of the Shire -- TOOK_PLACE_IN --> The Shire [R]
179. Battle of Helm's Deep -- PART_OF --> War of the Ring [R, A] †
180. Battle of the Pelennor Fields -- PART_OF --> War of the Ring [R, A] †
181. Battle of the Morannon -- PART_OF --> War of the Ring [R, A] †
