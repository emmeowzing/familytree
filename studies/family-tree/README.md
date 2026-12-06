# Complete family tree

How does every registered relative or research candidate connect, and which records support each link?

The diagram includes **all 265 people**, 23 household connectors, 69 ancestry-layout links and 234 relationship statements.

- [Mermaid diagram](#mermaid-diagram)
- [Hierarchical ancestor directory](directory.md)
- [Every person and source](people.md)
- [Download Mermaid source](family-tree.mmd)
- [Coverage receipt](coverage.json)

## Mermaid diagram

Select a person to open their source and relationship entry. The directory and person register provide ordinary Markdown links when a viewer disables diagram links. Dashed arrows retain provisional or family-reported claims. Small circular connectors represent existing household groups; membership alone does not assert marriage. The arrow points from the first named relationship role to the second. Unconnected candidates remain visible.

```mermaid
flowchart BT
  %% Every registered identity is declared, including isolated research leads.
  classDef documented fill:#E8F4EF,stroke:#6DAD98,color:#182C44
  classDef transcribed fill:#E5EEF8,stroke:#6B8CB0,color:#182C44
  classDef reported fill:#FFF3DB,stroke:#C79A4D,color:#182C44
  classDef unresolved fill:#EDF1F6,stroke:#98AAC0,color:#182C44,stroke-dasharray:4 3
  classDef junction fill:#875AB5,stroke:#875AB5,color:#FFFFFF
  p0["Abijah M. Lewis"]:::transcribed
  click p0 href "people.md#person-abijah-lewis" "Sources and relationships"
  p1["Alan Miller"]:::transcribed
  click p1 href "people.md#person-alan-miller" "Sources and relationships"
  p2["Alan Panek"]:::transcribed
  click p2 href "people.md#person-alan-panek" "Sources and relationships"
  p3["Albert Allis"]:::documented
  click p3 href "people.md#person-albert-allis" "Sources and relationships"
  p4["Albert Panek (John&#x27;s brother)"]:::transcribed
  click p4 href "people.md#person-albert-panek-brother" "Sources and relationships"
  p5["Albert Panek (John&#x27;s father)"]:::transcribed
  click p5 href "people.md#person-albert-panek-sr" "Sources and relationships"
  p6["Alice Panek"]:::transcribed
  click p6 href "people.md#person-alice-panek" "Sources and relationships"
  p7["Amanda (Cooper family)"]:::transcribed
  click p7 href "people.md#person-amanda-cooper" "Sources and relationships"
  p8["Amelia Ruth Misso"]:::transcribed
  click p8 href "people.md#person-amelia-misso" "Sources and relationships"
  p9["Andrew Fackler"]:::transcribed
  click p9 href "people.md#person-andrew-fackler" "Sources and relationships"
  p10["Andrew Jr. (James Fackler&#x27;s grandson)"]:::transcribed
  click p10 href "people.md#person-andrew-jr-fackler-grandchild" "Sources and relationships"
  p11["Ann Elizabeth Hile"]:::transcribed
  click p11 href "people.md#person-ann-hile" "Sources and relationships"
  p12["Anna Bernice Misso Piazza"]:::documented
  click p12 href "people.md#person-anna" "Sources and relationships"
  p13["Anna Panek (John&#x27;s sister)"]:::transcribed
  click p13 href "people.md#person-anna-panek-sister" "Sources and relationships"
  p14["Anna Polak"]:::transcribed
  click p14 href "people.md#person-anna-polak" "Sources and relationships"
  p15["Anna (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p15 href "people.md#person-anna-richard-grandchild" "Sources and relationships"
  p16["Antina Paolini"]:::documented
  click p16 href "people.md#person-antina-paolini" "Sources and relationships"
  p17["Arlene Allis"]:::documented
  click p17 href "people.md#person-arlene-allis" "Sources and relationships"
  p18["James Arthur Barry"]:::transcribed
  click p18 href "people.md#person-arthur-barry" "Sources and relationships"
  p19["Augusta Lindke"]:::transcribed
  click p19 href "people.md#person-augusta-lindke" "Sources and relationships"
  p20["Barbara Ann Shuler"]:::transcribed
  click p20 href "people.md#person-barbara-shuler" "Sources and relationships"
  p21["Ben Cooper"]:::transcribed
  click p21 href "people.md#person-ben-cooper" "Sources and relationships"
  p22["Bernard (Allen family)"]:::transcribed
  click p22 href "people.md#person-bernard-allen" "Sources and relationships"
  p23["Bethany Bentivegna"]:::transcribed
  click p23 href "people.md#person-bethany-bentivegna" "Sources and relationships"
  p24["Bethany Ricci"]:::transcribed
  click p24 href "people.md#person-bethany-ricci" "Sources and relationships"
  p25["Beverly (Fackler family)"]:::transcribed
  click p25 href "people.md#person-beverly-fackler" "Sources and relationships"
  p26["Bonnie Fackler Stremich"]:::documented
  click p26 href "people.md#person-bonnie" "Sources and relationships"
  p27["Bradley Klotzbach"]:::transcribed
  click p27 href "people.md#person-bradley-klotzbach" "Sources and relationships"
  p28["Brandon (Ricci family)"]:::transcribed
  click p28 href "people.md#person-brandon-ricci" "Sources and relationships"
  p29["Breianna Fatta"]:::transcribed
  click p29 href "people.md#person-breianna-fatta" "Sources and relationships"
  p30["Byron A. Barry"]:::transcribed
  click p30 href "people.md#person-byron-barry" "Sources and relationships"
  p31["Carl Fackler"]:::transcribed
  click p31 href "people.md#person-carl-fackler" "Sources and relationships"
  p32["Carla (Miller family)"]:::transcribed
  click p32 href "people.md#person-carla-miller" "Sources and relationships"
  p33["Carson James Gardner"]:::transcribed
  click p33 href "people.md#person-carson-gardner" "Sources and relationships"
  p34["Catherine Lewis"]:::transcribed
  click p34 href "people.md#person-catherine-lewis" "Sources and relationships"
  p35["Cathleen Mastrodicasa"]:::transcribed
  click p35 href "people.md#person-cathleen-mastrodicasa" "Sources and relationships"
  p36["Celeste M. Misso Rossi"]:::documented
  click p36 href "people.md#person-celeste" "Sources and relationships"
  p37["Charles C. Blissett *"]:::unresolved
  click p37 href "people.md#person-charles-blissett" "Sources and relationships"
  p38["Charles Dayworker"]:::transcribed
  click p38 href "people.md#person-charles-dayworker" "Sources and relationships"
  p39["Charlie (Bonnie&#x27;s grandchild)"]:::transcribed
  click p39 href "people.md#person-charlie-bonnie-grandchild" "Sources and relationships"
  p40["Christine (Miller family)"]:::transcribed
  click p40 href "people.md#person-christine-miller" "Sources and relationships"
  p41["Christopher Panek"]:::transcribed
  click p41 href "people.md#person-christopher-panek" "Sources and relationships"
  p42["Christy (Misso family)"]:::transcribed
  click p42 href "people.md#person-christy-misso" "Sources and relationships"
  p43["Clark Allis"]:::documented
  click p43 href "people.md#person-clark-allis" "Sources and relationships"
  p44["Clement Coy Allis"]:::documented
  click p44 href "people.md#person-clement-allis" "Sources and relationships"
  p45["Colleen Lathrop"]:::transcribed
  click p45 href "people.md#person-colleen-lathrop" "Sources and relationships"
  p46["Collin (James Fackler&#x27;s grandson)"]:::transcribed
  click p46 href "people.md#person-collin-fackler-grandchild" "Sources and relationships"
  p47["Colson (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p47 href "people.md#person-colson-richard-grandchild" "Sources and relationships"
  p48["Cora (Bonnie&#x27;s grandchild)"]:::transcribed
  click p48 href "people.md#person-cora-bonnie-grandchild" "Sources and relationships"
  p49["Cory Will"]:::transcribed
  click p49 href "people.md#person-cory-will" "Sources and relationships"
  p50["Courtney Kleinbach"]:::transcribed
  click p50 href "people.md#person-courtney-kleinbach" "Sources and relationships"
  p51["Daniel Ganson Aber *"]:::unresolved
  click p51 href "people.md#person-daniel-ganson-aber" "Sources and relationships"
  p52["David G. Pratt"]:::unresolved
  click p52 href "people.md#person-david-g-pratt" "Sources and relationships"
  p53["David Laverne Barry"]:::transcribed
  click p53 href "people.md#person-david-laverne-barry" "Sources and relationships"
  p54["Delphia Lewis"]:::transcribed
  click p54 href "people.md#person-delphia-lewis" "Sources and relationships"
  p55["Derek (Kleinbach family)"]:::transcribed
  click p55 href "people.md#person-derek-kleinbach" "Sources and relationships"
  p56["Diane (Fackler family)"]:::transcribed
  click p56 href "people.md#person-diane-fackler" "Sources and relationships"
  p57["Dorothy Elizabeth Fackler"]:::transcribed
  click p57 href "people.md#person-dorothy" "Sources and relationships"
  p58["Dorothy Allen"]:::transcribed
  click p58 href "people.md#person-dorothy-allen" "Sources and relationships"
  p59["James Earl Doyle"]:::reported
  click p59 href "people.md#person-doyle-start" "Sources and relationships"
  p60["Dudley Panek"]:::transcribed
  click p60 href "people.md#person-dudley-panek" "Sources and relationships"
  p61["Earl James Doyle"]:::documented
  click p61 href "people.md#person-earl-james-doyle" "Sources and relationships"
  p62["Edna Allis"]:::documented
  click p62 href "people.md#person-edna-allis" "Sources and relationships"
  p63["Edward Barry"]:::transcribed
  click p63 href "people.md#person-edward-barry-infant" "Sources and relationships"
  p64["Edward A. Doyle"]:::documented
  click p64 href "people.md#person-edward-doyle" "Sources and relationships"
  p65["Edward Fackler"]:::transcribed
  click p65 href "people.md#person-edward-fackler-later" "Sources and relationships"
  p66["E. J. Allis"]:::documented
  click p66 href "people.md#person-ej-allis" "Sources and relationships"
  p67["Elijah Allis"]:::unresolved
  click p67 href "people.md#person-elijah-allis" "Sources and relationships"
  p68["Elizabeth Allis"]:::documented
  click p68 href "people.md#person-elizabeth-allis" "Sources and relationships"
  p69["Elizabeth Dayworker"]:::transcribed
  click p69 href "people.md#person-elizabeth-dayworker" "Sources and relationships"
  p70["Elizabeth Jayne Klotzbach"]:::transcribed
  click p70 href "people.md#person-elizabeth-jayne-klotzbach" "Sources and relationships"
  p71["Elizabeth Spies"]:::transcribed
  click p71 href "people.md#person-elizabeth-older" "Sources and relationships"
  p72["Ellie Panek"]:::transcribed
  click p72 href "people.md#person-ellie-panek" "Sources and relationships"
  p73["Emily (Cooper family)"]:::transcribed
  click p73 href "people.md#person-emily-cooper" "Sources and relationships"
  p74["Emma (Bonnie&#x27;s grandchild)"]:::transcribed
  click p74 href "people.md#person-emma-bonnie-grandchild" "Sources and relationships"
  p75["Erica Gardner"]:::reported
  click p75 href "people.md#person-erica-gardner" "Sources and relationships"
  p76["Erma Allis"]:::documented
  click p76 href "people.md#person-erma-allis" "Sources and relationships"
  p77["Ethan Stremich"]:::transcribed
  click p77 href "people.md#person-ethan-stremich" "Sources and relationships"
  p78["Eulalie Panek"]:::transcribed
  click p78 href "people.md#person-eulalie-panek" "Sources and relationships"
  p79["Florence Rodon"]:::transcribed
  click p79 href "people.md#person-florence-rodon" "Sources and relationships"
  p80["Floyd W. Barry"]:::transcribed
  click p80 href "people.md#person-floyd-barry" "Sources and relationships"
  p81["Frances Ellen Pratt"]:::documented
  click p81 href "people.md#person-frances-e-doyle" "Sources and relationships"
  p82["Unnamed English-born father"]:::unresolved
  click p82 href "people.md#person-frances-father" "Sources and relationships"
  p83["Francis Blissett *"]:::unresolved
  click p83 href "people.md#person-francis-blissett" "Sources and relationships"
  p84["Frank Panek"]:::transcribed
  click p84 href "people.md#person-frank-panek" "Sources and relationships"
  p85["Gary Will"]:::transcribed
  click p85 href "people.md#person-gary-will" "Sources and relationships"
  p86["George N. Aber *"]:::unresolved
  click p86 href "people.md#person-george-n-aber" "Sources and relationships"
  p87["Gina Yaskivich"]:::transcribed
  click p87 href "people.md#person-gina-yaskivich" "Sources and relationships"
  p88["Gordon Allis"]:::documented
  click p88 href "people.md#person-gordon-allis" "Sources and relationships"
  p89["Grace (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p89 href "people.md#person-grace-richard-grandchild" "Sources and relationships"
  p90["Grady Panek"]:::transcribed
  click p90 href "people.md#person-grady-panek" "Sources and relationships"
  p91["Phyllis Fackler Misso"]:::documented
  click p91 href "people.md#person-grandmother-link" "Sources and relationships"
  p92["Guinevere (Panek family)"]:::transcribed
  click p92 href "people.md#person-guinevere-panek" "Sources and relationships"
  p93["Hannah Fisher"]:::transcribed
  click p93 href "people.md#person-hannah-fisher" "Sources and relationships"
  p94["Hannah (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p94 href "people.md#person-hannah-richard-grandchild" "Sources and relationships"
  p95["Elisabeth Hannah Talbot *"]:::unresolved
  click p95 href "people.md#person-hannah-talbot" "Sources and relationships"
  p96["Hannah Anne Tilling *"]:::unresolved
  click p96 href "people.md#person-hannah-tilling" "Sources and relationships"
  p97["Harriet Emma Blissett"]:::transcribed
  click p97 href "people.md#person-harriet-blissett" "Sources and relationships"
  p98["Helen Fackler"]:::transcribed
  click p98 href "people.md#person-helen-infant-fackler" "Sources and relationships"
  p99["Helen M. Fackler"]:::transcribed
  click p99 href "people.md#person-helen-m-fackler" "Sources and relationships"
  p100["Henry (Bonnie&#x27;s grandchild)"]:::transcribed
  click p100 href "people.md#person-henry-bonnie-grandchild" "Sources and relationships"
  p101["Herbert Coy Allis"]:::documented
  click p101 href "people.md#person-herbert-allis" "Sources and relationships"
  p102["Herbert L. Fackler"]:::transcribed
  click p102 href "people.md#person-herbert-fackler" "Sources and relationships"
  p103["Hettie E. Coy"]:::documented
  click p103 href "people.md#person-hettie-coy" "Sources and relationships"
  p104["Hezekiah Bullock"]:::transcribed
  click p104 href "people.md#person-hezekiah-bullock" "Sources and relationships"
  p105["Ida Pearl Mead"]:::documented
  click p105 href "people.md#person-ida-mead" "Sources and relationships"
  p106["Irene Misso"]:::documented
  click p106 href "people.md#person-irene" "Sources and relationships"
  p107["Irene Doyle Brown"]:::documented
  click p107 href "people.md#person-irene-doyle" "Sources and relationships"
  p108["Irvin Allis"]:::documented
  click p108 href "people.md#person-irvin-allis" "Sources and relationships"
  p109["Ishiah Lewis"]:::transcribed
  click p109 href "people.md#person-ishiah-lewis" "Sources and relationships"
  p110["Ivan Hugh Barry"]:::documented
  click p110 href "people.md#person-ivan-barry" "Sources and relationships"
  p111["J. Arthur Elson"]:::transcribed
  click p111 href "people.md#person-j-arthur-elson" "Sources and relationships"
  p112["Jack (Coffey family)"]:::transcribed
  click p112 href "people.md#person-jack-coffey" "Sources and relationships"
  p113["Jack (Maines family)"]:::transcribed
  click p113 href "people.md#person-jack-maines" "Sources and relationships"
  p114["Jackson (Bonnie&#x27;s grandchild)"]:::transcribed
  click p114 href "people.md#person-jackson-bonnie-grandchild" "Sources and relationships"
  p115["Jackson Lathrop"]:::transcribed
  click p115 href "people.md#person-jackson-lathrop" "Sources and relationships"
  p116["Jaiden (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p116 href "people.md#person-jaiden-richard-grandchild" "Sources and relationships"
  p117["James C. Allis"]:::documented
  click p117 href "people.md#person-james-allis" "Sources and relationships"
  p118["James Barry"]:::transcribed
  click p118 href "people.md#person-james-barry-1799" "Sources and relationships"
  p119["James L. Fackler"]:::documented
  click p119 href "people.md#person-james-f" "Sources and relationships"
  p120["James Panek"]:::transcribed
  click p120 href "people.md#person-james-panek" "Sources and relationships"
  p121["James Talbot *"]:::unresolved
  click p121 href "people.md#person-james-talbot" "Sources and relationships"
  p122["James Wooldridge (Janet&#x27;s grandchild)"]:::transcribed
  click p122 href "people.md#person-james-wooldridge-grandchild" "Sources and relationships"
  p123["James Wooldridge (Janet&#x27;s husband)"]:::transcribed
  click p123 href "people.md#person-james-wooldridge-sr" "Sources and relationships"
  p124["Janet Barry Doyle Wooldridge"]:::documented
  click p124 href "people.md#person-janet-barry" "Sources and relationships"
  p125["Jason (Lathrop family)"]:::transcribed
  click p125 href "people.md#person-jason-lathrop" "Sources and relationships"
  p126["Jason Stremich"]:::transcribed
  click p126 href "people.md#person-jason-stremich" "Sources and relationships"
  p127["Jay B. Doyle"]:::documented
  click p127 href "people.md#person-jay-doyle" "Sources and relationships"
  p128["Jean Catherine Doyle"]:::transcribed
  click p128 href "people.md#person-jean-catherine-doyle" "Sources and relationships"
  p129["Jeanette Aber"]:::transcribed
  click p129 href "people.md#person-jeanette-aber" "Sources and relationships"
  p130["Jeanette S. Barry"]:::transcribed
  click p130 href "people.md#person-jeanette-barry" "Sources and relationships"
  p131["Jeff (Rybicki family)"]:::transcribed
  click p131 href "people.md#person-jeff-rybicki" "Sources and relationships"
  p132["Jennifer Ratajczak"]:::transcribed
  click p132 href "people.md#person-jennifer-ratajczak" "Sources and relationships"
  p133["Jennifer Rose"]:::transcribed
  click p133 href "people.md#person-jennifer-rose" "Sources and relationships"
  p134["Jerry Vernon Doyle"]:::transcribed
  click p134 href "people.md#person-jerry-vernon-doyle" "Sources and relationships"
  p135["Jesse Miller"]:::transcribed
  click p135 href "people.md#person-jesse-miller" "Sources and relationships"
  p136["Jessica (Panek family)"]:::transcribed
  click p136 href "people.md#person-jessica-panek" "Sources and relationships"
  p137["Jillian Doyle"]:::reported
  click p137 href "people.md#person-jillian-doyle" "Sources and relationships"
  p138["John Fackler (1903 directory)"]:::unresolved
  click p138 href "people.md#person-john-1903" "Sources and relationships"
  p139["John Doyle"]:::transcribed
  click p139 href "people.md#person-john-doyle-uncle" "Sources and relationships"
  p140["John F. Doyle"]:::transcribed
  click p140 href "people.md#person-john-f-doyle" "Sources and relationships"
  p141["John Edward Fackler"]:::documented
  click p141 href "people.md#person-john-fackler" "Sources and relationships"
  p142["John Francis Panek"]:::transcribed
  click p142 href "people.md#person-john-francis-panek" "Sources and relationships"
  p143["John Misso Jr."]:::documented
  click p143 href "people.md#person-john-jr" "Sources and relationships"
  p144["John Martin Doyle"]:::documented
  click p144 href "people.md#person-john-m-doyle" "Sources and relationships"
  p145["John Misso"]:::documented
  click p145 href "people.md#person-john-misso" "Sources and relationships"
  p146["John P. Fackler (1903 directory)"]:::unresolved
  click p146 href "people.md#person-john-p-1903" "Sources and relationships"
  p147["John Philip Fackler Jr."]:::transcribed
  click p147 href "people.md#person-jonathan-jr" "Sources and relationships"
  p148["John Philip Fackler Sr."]:::transcribed
  click p148 href "people.md#person-jonathan-sr" "Sources and relationships"
  p149["Joseph (Anna&#x27;s grandson)"]:::transcribed
  click p149 href "people.md#person-joseph-anna-grandchild" "Sources and relationships"
  p150["Joseph Raver Hile"]:::transcribed
  click p150 href "people.md#person-joseph-hile" "Sources and relationships"
  p151["Joseph Piazza Jr."]:::transcribed
  click p151 href "people.md#person-joseph-piazza-jr" "Sources and relationships"
  p152["Joseph Piazza"]:::transcribed
  click p152 href "people.md#person-joseph-piazza-sr" "Sources and relationships"
  p153["Josephine Panek"]:::transcribed
  click p153 href "people.md#person-josephine-panek" "Sources and relationships"
  p154["Josh Misso"]:::reported
  click p154 href "people.md#person-josh-misso" "Sources and relationships"
  p155["Judy Maines"]:::transcribed
  click p155 href "people.md#person-judy-maines" "Sources and relationships"
  p156["Julia Gabriel"]:::transcribed
  click p156 href "people.md#person-julia-gabriel" "Sources and relationships"
  p157["Juliana (Anna&#x27;s great-grandchild)"]:::transcribed
  click p157 href "people.md#person-juliana-anna-greatgrandchild" "Sources and relationships"
  p158["Kaitlyn Panek"]:::transcribed
  click p158 href "people.md#person-kaitlyn-panek" "Sources and relationships"
  p159["Karalyn Klotzbach"]:::transcribed
  click p159 href "people.md#person-karalyn-klotzbach" "Sources and relationships"
  p160["Kathryn Klotzbach"]:::transcribed
  click p160 href "people.md#person-kathryn-klotzbach" "Sources and relationships"
  p161["Kathy Gabby"]:::transcribed
  click p161 href "people.md#person-kathy-gabby" "Sources and relationships"
  p162["Kayla (Janet&#x27;s grandchild)"]:::transcribed
  click p162 href "people.md#person-kayla-janet-grandchild" "Sources and relationships"
  p163["Kerry (Panek family)"]:::transcribed
  click p163 href "people.md#person-kerry-panek" "Sources and relationships"
  p164["Kevin Miller"]:::transcribed
  click p164 href "people.md#person-kevin-miller" "Sources and relationships"
  p165["Kim (Panek family)"]:::transcribed
  click p165 href "people.md#person-kim-panek" "Sources and relationships"
  p166["Kristin Will"]:::transcribed
  click p166 href "people.md#person-kristin-will" "Sources and relationships"
  p167["Laverne A. Lewis"]:::transcribed
  click p167 href "people.md#person-laverne-lewis" "Sources and relationships"
  p168["Lena (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p168 href "people.md#person-lena-richard-grandchild" "Sources and relationships"
  p169["Leonard Fackler"]:::transcribed
  click p169 href "people.md#person-leonard" "Sources and relationships"
  p170["Lillian F. Plummer"]:::transcribed
  click p170 href "people.md#person-lillian-plummer" "Sources and relationships"
  p171["Lindsey Doyle"]:::reported
  click p171 href "people.md#person-lindsey-doyle" "Sources and relationships"
  p172["Lizzie Fackler"]:::transcribed
  click p172 href "people.md#person-lizzie-fackler" "Sources and relationships"
  p173["Lola Barry"]:::transcribed
  click p173 href "people.md#person-lola-barry" "Sources and relationships"
  p174["Lorenzo C. Aber"]:::transcribed
  click p174 href "people.md#person-lorenzo-aber" "Sources and relationships"
  p175["Lorijean (Panek family)"]:::transcribed
  click p175 href "people.md#person-lorijean-panek" "Sources and relationships"
  p176["Louis Lorenzo Barry"]:::transcribed
  click p176 href "people.md#person-louis-lorenzo-barry" "Sources and relationships"
  p177["Lydia Ann Aber"]:::transcribed
  click p177 href "people.md#person-lydia-ann-aber" "Sources and relationships"
  p178["Lydia (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p178 href "people.md#person-lydia-richard-grandchild" "Sources and relationships"
  p179["Lydia Warren"]:::unresolved
  click p179 href "people.md#person-lydia-warren" "Sources and relationships"
  p180["Madelyn (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p180 href "people.md#person-madelyn-richard-grandchild" "Sources and relationships"
  p181["Margie Barry"]:::transcribed
  click p181 href "people.md#person-margie-barry" "Sources and relationships"
  p182["Marguerite Fackler Churchill"]:::documented
  click p182 href "people.md#person-marguerite" "Sources and relationships"
  p183["Mariea Fackler Draper"]:::documented
  click p183 href "people.md#person-mariea" "Sources and relationships"
  p184["Marilyn (Fackler family)"]:::transcribed
  click p184 href "people.md#person-marilyn-fackler" "Sources and relationships"
  p185["Marina (Anna&#x27;s grandchild)"]:::transcribed
  click p185 href "people.md#person-marina-anna-grandchild" "Sources and relationships"
  p186["Marjorie Lewis"]:::transcribed
  click p186 href "people.md#person-marjorie-lewis" "Sources and relationships"
  p187["Marriet Tucker"]:::transcribed
  click p187 href "people.md#person-marriet-tucker" "Sources and relationships"
  p188["Martha Bullock"]:::transcribed
  click p188 href "people.md#person-martha-bullock" "Sources and relationships"
  p189["Mary (Barry family)"]:::transcribed
  click p189 href "people.md#person-mary-barry" "Sources and relationships"
  p190["Mary A. Cook"]:::transcribed
  click p190 href "people.md#person-mary-cook" "Sources and relationships"
  p191["Mary Sumeriski"]:::transcribed
  click p191 href "people.md#person-mary-sumeriski" "Sources and relationships"
  p192["Patricia Ann Doyle"]:::reported
  click p192 href "people.md#person-maternal-link" "Sources and relationships"
  p193["Matt (Gardner family)"]:::transcribed
  click p193 href "people.md#person-matt-gardner" "Sources and relationships"
  p194["Matthew Panek"]:::transcribed
  click p194 href "people.md#person-matthew-panek" "Sources and relationships"
  p195["May Coy Allis"]:::documented
  click p195 href "people.md#person-may-allis" "Sources and relationships"
  p196["Megan (Miller family)"]:::transcribed
  click p196 href "people.md#person-megan-miller" "Sources and relationships"
  p197["Melvin F. Barry"]:::transcribed
  click p197 href "people.md#person-melvin-barry" "Sources and relationships"
  p198["Michele (Panek family)"]:::transcribed
  click p198 href "people.md#person-michele-panek" "Sources and relationships"
  p199["Mildred Misso Princiavelli"]:::documented
  click p199 href "people.md#person-mildred" "Sources and relationships"
  p200["Mildred Robertson"]:::transcribed
  click p200 href "people.md#person-mildred-robertson" "Sources and relationships"
  p201["Morris Allis"]:::documented
  click p201 href "people.md#person-morris-allis" "Sources and relationships"
  p202["Nellie Panek"]:::transcribed
  click p202 href "people.md#person-nellie-panek" "Sources and relationships"
  p203["Nelson C. Misso"]:::documented
  click p203 href "people.md#person-nelson" "Sources and relationships"
  p204["Norman Misso"]:::documented
  click p204 href "people.md#person-norman" "Sources and relationships"
  p205["Oliver J. Allis"]:::documented
  click p205 href "people.md#person-oliver-allis" "Sources and relationships"
  p206["Otto Misso"]:::documented
  click p206 href "people.md#person-otto" "Sources and relationships"
  p207["Patience Irons *"]:::unresolved
  click p207 href "people.md#person-patience-irons" "Sources and relationships"
  p208["Paula Miller"]:::transcribed
  click p208 href "people.md#person-paula-miller" "Sources and relationships"
  p209["Pauline Lillian Lewis"]:::documented
  click p209 href "people.md#person-pauline-lewis" "Sources and relationships"
  p210["Pearl Allis"]:::documented
  click p210 href "people.md#person-pearl-allis" "Sources and relationships"
  p211["Peter Panek"]:::transcribed
  click p211 href "people.md#person-peter-panek" "Sources and relationships"
  p212["Philip Panek"]:::transcribed
  click p212 href "people.md#person-philip-panek" "Sources and relationships"
  p213["Preston Alan Panek"]:::transcribed
  click p213 href "people.md#person-preston-panek" "Sources and relationships"
  p214["Preston (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p214 href "people.md#person-preston-richard-grandchild" "Sources and relationships"
  p215["Raymond (Ratajczak family)"]:::transcribed
  click p215 href "people.md#person-raymond-ratajczak" "Sources and relationships"
  p216["Rebecca Grillo"]:::transcribed
  click p216 href "people.md#person-rebecca-grillo" "Sources and relationships"
  p217["Richard S. Miller"]:::transcribed
  click p217 href "people.md#person-richard-miller" "Sources and relationships"
  p218["Richard (Rodon family)"]:::transcribed
  click p218 href "people.md#person-richard-rodon" "Sources and relationships"
  p219["Robert P. Fackler"]:::transcribed
  click p219 href "people.md#person-robert-fackler" "Sources and relationships"
  p220["Roger L. Misso"]:::documented
  click p220 href "people.md#person-roger" "Sources and relationships"
  p221["Roger Fackler"]:::transcribed
  click p221 href "people.md#person-roger-fackler" "Sources and relationships"
  p222["Roger Misso II"]:::reported
  click p222 href "people.md#person-roger-misso-ii" "Sources and relationships"
  p223["Roger Misso III"]:::reported
  click p223 href "people.md#person-roger-misso-iii" "Sources and relationships"
  p224["Ronnie Barry"]:::transcribed
  click p224 href "people.md#person-ronnie-barry" "Sources and relationships"
  p225["Ruth Allis"]:::documented
  click p225 href "people.md#person-ruth-allis" "Sources and relationships"
  p226["Ruth W. Fackler"]:::transcribed
  click p226 href "people.md#person-ruth-fackler" "Sources and relationships"
  p227["Ryan (Klotzbach family)"]:::transcribed
  click p227 href "people.md#person-ryan-klotzbach" "Sources and relationships"
  p228["Sabrina Goodyear"]:::transcribed
  click p228 href "people.md#person-sabrina-goodyear" "Sources and relationships"
  p229["Sadie (Richard Miller&#x27;s grandchild)"]:::transcribed
  click p229 href "people.md#person-sadie-richard-grandchild" "Sources and relationships"
  p230["Sandra Messina"]:::transcribed
  click p230 href "people.md#person-sandra-messina" "Sources and relationships"
  p231["Sandra (Misso family)"]:::transcribed
  click p231 href "people.md#person-sandra-misso" "Sources and relationships"
  p232["Sarah E. Wheeler"]:::documented
  click p232 href "people.md#person-sarah-wheeler" "Sources and relationships"
  p233["Scott Miller"]:::transcribed
  click p233 href "people.md#person-scott-miller" "Sources and relationships"
  p234["Scott Stremich"]:::transcribed
  click p234 href "people.md#person-scott-stremich" "Sources and relationships"
  p235["Sean Maher"]:::transcribed
  click p235 href "people.md#person-sean-maher" "Sources and relationships"
  p236["Serena Doyle"]:::reported
  click p236 href "people.md#person-serena-doyle" "Sources and relationships"
  p237["Seth A. Allis"]:::documented
  click p237 href "people.md#person-seth-allis" "Sources and relationships"
  p238["Shane Cooper"]:::transcribed
  click p238 href "people.md#person-shane-cooper" "Sources and relationships"
  p239["Shane (Janet&#x27;s grandchild)"]:::transcribed
  click p239 href "people.md#person-shane-janet-grandchild" "Sources and relationships"
  p240["Sharon Miller"]:::transcribed
  click p240 href "people.md#person-sharon-miller" "Sources and relationships"
  p241["Shaun Panek"]:::transcribed
  click p241 href "people.md#person-shaun-panek" "Sources and relationships"
  p242["Sophia (Anna&#x27;s great-grandchild)"]:::transcribed
  click p242 href "people.md#person-sophia-anna-greatgrandchild" "Sources and relationships"
  p243["Spence (Stremich family)"]:::transcribed
  click p243 href "people.md#person-spence-stremich" "Sources and relationships"
  p244["Stanley H. Doyle"]:::documented
  click p244 href "people.md#person-stanley-doyle" "Sources and relationships"
  p245["Stephanie (Doyle family)"]:::transcribed
  click p245 href "people.md#person-stephanie-doyle" "Sources and relationships"
  p246["Stephen (Anna&#x27;s grandson)"]:::transcribed
  click p246 href "people.md#person-stephen-anna-grandchild" "Sources and relationships"
  p247["Stephen Piazza"]:::transcribed
  click p247 href "people.md#person-stephen-piazza" "Sources and relationships"
  p248["Steven Miller"]:::transcribed
  click p248 href "people.md#person-steven-miller" "Sources and relationships"
  p249["Susan Coffey"]:::transcribed
  click p249 href "people.md#person-susan-coffey" "Sources and relationships"
  p250["Susie (Miller family)"]:::transcribed
  click p250 href "people.md#person-susie-miller" "Sources and relationships"
  p251["Sylvester S. Lewis"]:::transcribed
  click p251 href "people.md#person-sylvester-lewis" "Sources and relationships"
  p252["Thomas W. Allis"]:::documented
  click p252 href "people.md#person-thomas-allis" "Sources and relationships"
  p253["Thomas Doyle"]:::documented
  click p253 href "people.md#person-thomas-doyle" "Sources and relationships"
  p254["Tim Fackler"]:::transcribed
  click p254 href "people.md#person-tim-fackler" "Sources and relationships"
  p255["Todd Panek"]:::transcribed
  click p255 href "people.md#person-todd-panek" "Sources and relationships"
  p256["Emma Doyle"]:::reported
  click p256 href "people.md#person-tree-proband" "Sources and relationships"
  p257["Valerie (Anna&#x27;s grandchild)"]:::transcribed
  click p257 href "people.md#person-valerie-anna-grandchild" "Sources and relationships"
  p258["Viola Allis"]:::documented
  click p258 href "people.md#person-viola-allis" "Sources and relationships"
  p259["Walter Aber"]:::transcribed
  click p259 href "people.md#person-walter-aber-infant" "Sources and relationships"
  p260["Walter M. Lewis"]:::transcribed
  click p260 href "people.md#person-walter-lewis" "Sources and relationships"
  p261["Wesley Alpheus Aber *"]:::unresolved
  click p261 href "people.md#person-wesley-alpheus-aber" "Sources and relationships"
  p262["Wesley F. Barry"]:::transcribed
  click p262 href "people.md#person-wesley-barry" "Sources and relationships"
  p263["William Cook"]:::transcribed
  click p263 href "people.md#person-william-cook" "Sources and relationships"
  p264["William M. Doyle"]:::documented
  click p264 href "people.md#person-william-doyle" "Sources and relationships"
  h0((" ")):::junction
  p174 --- h0
  p177 --- h0
  h1((" ")):::junction
  p262 --- h1
  p129 --- h1
  h2((" ")):::junction
  p118 --- h2
  p188 --- h2
  h3((" ")):::junction
  p110 --- h3
  p209 --- h3
  h4((" ")):::junction
  p18 --- h4
  p170 --- h4
  h5((" ")):::junction
  p37 --- h5
  p95 --- h5
  h6((" ")):::junction
  p83 --- h6
  p96 --- h6
  h7((" ")):::junction
  p44 --- h7
  p105 --- h7
  h8((" ")):::junction
  p38 --- h8
  p93 --- h8
  h9((" ")):::junction
  p144 --- h9
  p81 --- h9
  h10((" ")):::junction
  p141 --- h10
  p210 --- h10
  h11((" ")):::junction
  p147 --- h11
  p190 --- h11
  h12((" ")):::junction
  p148 --- h12
  p71 --- h12
  h13((" ")):::junction
  p150 --- h13
  p187 --- h13
  h14((" ")):::junction
  p117 --- h14
  p232 --- h14
  h15((" ")):::junction
  p169 --- h15
  p69 --- h15
  h16((" ")):::junction
  p0 --- h16
  p97 --- h16
  h17((" ")):::junction
  p109 --- h17
  p34 --- h17
  h18((" ")):::junction
  p260 --- h18
  p11 --- h18
  h19((" ")):::junction
  p145 --- h19
  p16 --- h19
  h20((" ")):::junction
  p205 --- h20
  p103 --- h20
  h21((" ")):::junction
  p252 --- h21
  p68 --- h21
  h22((" ")):::junction
  p263 --- h22
  p19 --- h22
  h19 -->|"ancestry layout"| p36
  h19 -->|"ancestry layout"| p206
  h19 -->|"ancestry layout"| p12
  h19 -->|"ancestry layout"| p199
  h19 -->|"ancestry layout"| p143
  h19 -->|"ancestry layout"| p204
  h19 -->|"ancestry layout"| p203
  h19 -->|"ancestry layout"| p106
  h19 -->|"ancestry layout"| p220
  p220 -.->|"ancestry layout"| p192
  h7 -->|"ancestry layout"| p210
  h10 -->|"ancestry layout"| p91
  h10 -->|"ancestry layout"| p182
  h10 -->|"ancestry layout"| p183
  h10 -->|"ancestry layout"| p26
  h10 -->|"ancestry layout"| p119
  h21 -->|"ancestry layout"| p117
  h14 -->|"ancestry layout"| p205
  h20 -->|"ancestry layout"| p44
  h14 -->|"ancestry layout"| p225
  h14 -->|"ancestry layout"| p66
  h14 -->|"ancestry layout"| p237
  h14 -->|"ancestry layout"| p43
  h20 -->|"ancestry layout"| p101
  h20 -->|"ancestry layout"| p195
  h7 -->|"ancestry layout"| p201
  h7 -->|"ancestry layout"| p3
  h7 -->|"ancestry layout"| p108
  h7 -->|"ancestry layout"| p88
  h7 -->|"ancestry layout"| p258
  h7 -->|"ancestry layout"| p76
  h7 -->|"ancestry layout"| p17
  h7 -->|"ancestry layout"| p62
  h12 -->|"ancestry layout"| p147
  h12 -->|"ancestry layout"| p169
  h11 -->|"ancestry layout"| p57
  h11 -->|"ancestry layout"| p226
  h11 -->|"ancestry layout"| p99
  h12 -->|"ancestry layout"| p172
  h12 -->|"ancestry layout"| p219
  h15 -->|"ancestry layout"| p31
  h15 -->|"ancestry layout"| p98
  h15 -->|"ancestry layout"| p102
  h9 -->|"ancestry layout"| p61
  p61 -.->|"ancestry layout"| p59
  h9 -->|"ancestry layout"| p264
  h9 -->|"ancestry layout"| p107
  h9 -->|"ancestry layout"| p244
  h9 -->|"ancestry layout"| p64
  h9 -->|"ancestry layout"| p253
  h9 -->|"ancestry layout"| p127
  h3 -->|"ancestry layout"| p124
  h4 -->|"ancestry layout"| p80
  h4 -->|"ancestry layout"| p53
  h4 -->|"ancestry layout"| p173
  h4 -->|"ancestry layout"| p30
  h4 -->|"ancestry layout"| p181
  h4 -->|"ancestry layout"| p130
  h1 -->|"ancestry layout"| p197
  h1 -->|"ancestry layout"| p176
  h1 -->|"ancestry layout"| p63
  h0 -->|"ancestry layout"| p259
  h16 -->|"ancestry layout"| p186
  h16 -->|"ancestry layout"| p167
  h18 -->|"ancestry layout"| p251
  h18 -->|"ancestry layout"| p54
  h9 -->|"ancestry layout"| p128
  h9 -->|"ancestry layout"| p134
  h9 -->|"ancestry layout"| p140
  p174 -.->|"parent-child"| p86
  p177 -.->|"parent-child"| p86
  p174 -.->|"parent-child"| p51
  p177 -.->|"parent-child"| p51
  p174 -.->|"parent-child"| p261
  p177 -.->|"parent-child"| p261
  p207 -.->|"parent-child"| p188
  p104 -.->|"spouse"| p207
  p220 -->|"spouse"| p91
  p91 -.->|"parent-child"| p192
  p82 -.->|"parent-child"| p81
  p67 -.->|"parent-child"| p252
  p179 -.->|"parent-child"| p252
  p192 -.->|"parent-child"| p256
  p59 -.->|"parent-child"| p256
  p61 -->|"spouse"| p124
  p124 -->|"parent-child"| p59
  p147 -->|"parent-child"| p141
  p190 -->|"parent-child"| p141
  p263 -->|"parent-child"| p190
  p19 -->|"parent-child"| p190
  p38 -->|"parent-child"| p69
  p93 -->|"parent-child"| p69
  p18 -->|"parent-child"| p110
  p170 -->|"parent-child"| p110
  p262 -->|"parent-child"| p18
  p129 -->|"parent-child"| p18
  p118 -->|"parent-child"| p262
  p188 -->|"parent-child"| p262
  p174 -->|"parent-child"| p129
  p177 -->|"parent-child"| p129
  p0 -->|"parent-child"| p209
  p97 -->|"parent-child"| p209
  p260 -->|"parent-child"| p0
  p11 -->|"parent-child"| p0
  p109 -->|"parent-child"| p260
  p34 -->|"parent-child"| p260
  p150 -->|"parent-child"| p11
  p187 -->|"parent-child"| p11
  p37 -.->|"parent-child"| p97
  p95 -.->|"parent-child"| p97
  p83 -.->|"parent-child"| p37
  p96 -.->|"parent-child"| p37
  p104 -->|"parent-child"| p188
  p121 -.->|"parent-child"| p95
  p52 -->|"sibling-in-law"| p144
  p52 -.->|"sibling"| p81
  p256 -.->|"sibling"| p171
  p220 -->|"grandparent-grandchild"| p171
  p124 -->|"grandparent-grandchild"| p171
  p256 -.->|"sibling"| p236
  p220 -->|"grandparent-grandchild"| p236
  p124 -->|"grandparent-grandchild"| p236
  p256 -.->|"sibling"| p137
  p220 -->|"grandparent-grandchild"| p137
  p124 -->|"grandparent-grandchild"| p137
  p220 -->|"parent-child"| p240
  p192 -->|"sibling"| p240
  p256 -.->|"niece-nephew-aunt-uncle"| p240
  p220 -->|"parent-child"| p222
  p192 -->|"sibling"| p222
  p222 -->|"listed-companion"| p231
  p220 -->|"parent-child"| p45
  p192 -->|"sibling"| p45
  p45 -->|"listed-companion"| p125
  p222 -.->|"parent-child"| p223
  p256 -.->|"cousin"| p223
  p220 -->|"grandparent-grandchild"| p223
  p256 -.->|"cousin"| p154
  p220 -->|"grandparent-grandchild"| p154
  p256 -.->|"cousin"| p75
  p220 -->|"grandparent-grandchild"| p75
  p220 -->|"grandparent-grandchild"| p158
  p220 -->|"grandparent-grandchild"| p233
  p220 -->|"grandparent-grandchild"| p35
  p220 -->|"grandparent-grandchild"| p115
  p158 -->|"listed-companion"| p212
  p223 -->|"listed-companion"| p42
  p75 -->|"listed-companion"| p193
  p171 -->|"listed-companion"| p131
  p220 -->|"great-grandparent-great-grandchild"| p8
  p220 -->|"great-grandparent-great-grandchild"| p33
  p220 -->|"great-grandparent-great-grandchild"| p213
  p124 -->|"parent-child"| p139
  p59 -->|"sibling"| p139
  p139 -->|"listed-companion"| p245
  p124 -->|"spouse"| p123
  p124 -->|"listed-grandchild"| p239
  p124 -->|"listed-grandchild"| p162
  p124 -->|"listed-grandchild"| p21
  p124 -->|"listed-grandchild"| p238
  p124 -->|"listed-grandchild"| p24
  p124 -->|"listed-grandchild"| p29
  p124 -->|"listed-grandchild"| p50
  p124 -->|"listed-grandchild"| p122
  p21 -->|"listed-companion"| p7
  p238 -->|"listed-companion"| p73
  p24 -->|"listed-companion"| p28
  p50 -->|"listed-companion"| p55
  p124 -->|"sibling"| p161
  p124 -->|"sibling"| p224
  p224 -->|"listed-companion"| p189
  p91 -->|"sibling"| p155
  p26 -->|"sibling"| p155
  p119 -->|"sibling"| p155
  p91 -->|"sibling"| p65
  p26 -->|"sibling"| p65
  p119 -->|"sibling"| p65
  p91 -->|"sibling"| p221
  p26 -->|"sibling"| p221
  p119 -->|"sibling"| p221
  p155 -->|"listed-companion"| p113
  p65 -->|"listed-companion"| p56
  p221 -->|"listed-companion"| p184
  p26 -->|"parent-child"| p126
  p26 -->|"parent-child"| p132
  p26 -->|"parent-child"| p234
  p126 -->|"listed-companion"| p133
  p132 -->|"listed-companion"| p215
  p26 -->|"grandparent-grandchild"| p100
  p26 -->|"grandparent-grandchild"| p48
  p26 -->|"grandparent-grandchild"| p39
  p26 -->|"grandparent-grandchild"| p74
  p26 -->|"grandparent-grandchild"| p114
  p26 -->|"grandparent-grandchild"| p77
  p26 -->|"listed-companion"| p243
  p119 -->|"spouse"| p25
  p119 -->|"parent-child"| p254
  p119 -->|"parent-child"| p9
  p254 -->|"listed-companion"| p23
  p9 -->|"listed-companion"| p87
  p119 -->|"grandparent-grandchild"| p10
  p119 -->|"grandparent-grandchild"| p46
  p12 -->|"spouse"| p152
  p12 -->|"parent-child"| p230
  p152 -->|"parent-child"| p230
  p12 -->|"parent-child"| p151
  p152 -->|"parent-child"| p151
  p12 -->|"parent-child"| p247
  p152 -->|"parent-child"| p247
  p12 -->|"grandparent-grandchild"| p228
  p12 -->|"grandparent-grandchild"| p246
  p12 -->|"grandparent-grandchild"| p257
  p12 -->|"grandparent-grandchild"| p149
  p12 -->|"grandparent-grandchild"| p185
  p12 -->|"great-grandparent-great-grandchild"| p242
  p12 -->|"great-grandparent-great-grandchild"| p157
  p217 -->|"parent-child"| p216
  p217 -->|"parent-child"| p208
  p217 -->|"parent-child"| p248
  p248 -->|"listed-companion"| p32
  p233 -->|"listed-companion"| p196
  p1 -->|"listed-companion"| p250
  p164 -->|"listed-companion"| p40
  p217 -->|"sibling"| p1
  p217 -->|"sibling"| p164
  p217 -->|"grandparent-grandchild"| p15
  p217 -->|"grandparent-grandchild"| p168
  p217 -->|"grandparent-grandchild"| p116
  p217 -->|"grandparent-grandchild"| p214
  p217 -->|"grandparent-grandchild"| p89
  p217 -->|"grandparent-grandchild"| p178
  p217 -->|"grandparent-grandchild"| p94
  p217 -->|"grandparent-grandchild"| p180
  p217 -->|"grandparent-grandchild"| p229
  p217 -->|"grandparent-grandchild"| p47
  p142 -->|"spouse"| p20
  p142 -->|"parent-child"| p211
  p20 -->|"parent-child"| p211
  p142 -->|"parent-child"| p120
  p20 -->|"parent-child"| p120
  p142 -->|"parent-child"| p255
  p20 -->|"parent-child"| p255
  p211 -->|"listed-companion"| p175
  p120 -->|"listed-companion"| p163
  p255 -->|"listed-companion"| p85
  p142 -->|"sibling"| p84
  p142 -->|"sibling"| p4
  p142 -->|"sibling"| p153
  p142 -->|"sibling"| p13
  p142 -->|"sibling"| p202
  p142 -->|"sibling"| p191
  p142 -->|"sibling"| p156
  p142 -->|"sibling"| p58
  p142 -->|"sibling"| p249
  p142 -->|"sibling"| p79
  p58 -->|"listed-companion"| p22
  p249 -->|"listed-companion"| p112
  p79 -->|"listed-companion"| p218
  p142 -->|"grandparent-grandchild"| p241
  p142 -->|"grandparent-grandchild"| p41
  p142 -->|"grandparent-grandchild"| p2
  p142 -->|"grandparent-grandchild"| p160
  p142 -->|"grandparent-grandchild"| p194
  p142 -->|"grandparent-grandchild"| p166
  p142 -->|"grandparent-grandchild"| p49
  p241 -->|"listed-companion"| p198
  p41 -->|"listed-companion"| p165
  p2 -->|"listed-companion"| p92
  p160 -->|"listed-companion"| p227
  p194 -->|"listed-companion"| p136
  p166 -->|"listed-companion"| p235
  p142 -->|"great-grandparent-great-grandchild"| p6
  p142 -->|"great-grandparent-great-grandchild"| p72
  p142 -->|"great-grandparent-great-grandchild"| p159
  p142 -->|"great-grandparent-great-grandchild"| p27
  p142 -->|"great-grandparent-great-grandchild"| p70
  p142 -->|"great-grandparent-great-grandchild"| p60
  p142 -->|"great-grandparent-great-grandchild"| p90
  p142 -->|"great-grandparent-great-grandchild"| p78
  p217 -->|"parent-child"| p158
  p217 -->|"parent-child"| p233
  p240 -.->|"parent-child"| p158
  p240 -.->|"parent-child"| p233
  p135 -->|"parent-child"| p217
  p200 -->|"parent-child"| p217
  p5 -->|"parent-child"| p142
  p14 -->|"parent-child"| p142
  p142 -->|"grandparent-grandchild"| p212
  p148 -->|"parent-child"| p147
  p71 -->|"parent-child"| p147
  p148 -->|"parent-child"| p169
  p71 -->|"parent-child"| p169
  p147 -->|"spouse"| p190
  p169 -->|"spouse"| p69
  p38 -->|"parent-child"| p69
  p93 -->|"parent-child"| p69
  p138 -->|"co-resident"| p146
  p146 -.->|"possible-same-person"| p147
  p147 -->|"parent-child"| p141
  p190 -->|"parent-child"| p141
  p147 -->|"parent-child"| p57
  p190 -->|"parent-child"| p57
  p169 -->|"household-association"| p111
```

## Regenerate

From the existing checkout with its locked Python environment:

```sh
poetry run kinship-study family
poetry run kinship-study family --check
```

The historical ancestry plot and complete network plot retain the larger cards and adjacent partner junctions. See [the plot study](../kinship-network/README.md) and [generation guide](../../docs/studies.md).
