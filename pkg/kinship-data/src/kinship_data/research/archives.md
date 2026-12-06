# Free archive coverage and access

Observed December 5, 2026. Holdings describe where to search, not completed
person-by-person coverage. Every attempted search has a separate bounded receipt.
No paid subscription, purchase or outreach was used for this pass.

| Archive or title | Relevant coverage | Access and next action |
| --- | --- | --- |
| Medina Tribune | 1857-1951 | NYS Historic Newspapers is accessible through native Firefox. Direct HTTP receives a Cloudflare challenge; use the public browser search and page-PDF controls. |
| Medina Register | 1882-1911 | Same archive; holdings do not establish every issue survives. |
| Medina Daily Journal | 1903-1932 | Same archive. |
| Medina Daily Journal and Medina Register | 1932-1971 | Priority: Antina in May 1953, Ida in December 1954, Clement in March 1958, John Misso in May 1963. |
| Journal-Register | 1970-2014 | Priority: Earl Doyle in November 1999 and later family death notices. |
| Brockport Republic | Library death index 1856-1925; marriage index separately | Index accessed. James C. Allis: May 3, 1888, p. 2 col. 3 and p. 3 col. 5. Hattie Coy Allis: May 1, 1924, p. 5 col. 3. Original notices still pending. |
| Rochester Democrat and Chronicle | Library clipping files; specific dates retained | Jay E. Allis: July 2, 1939, RVF Bio Men V.5, scrapbook p. 12. Identity and clipping text remain to be checked. |
| Westside News | Published online death-notice pages | Matched Pearl Fackler (2001) and Jay Doyle (2004) notices reviewed. |
| Genoa Tribune | Specific March 8, 1912 issue | Fifth PDF page, column 3 inspected: Clark Allis and the Medina peach crop. Family identity is qualified in the timeline. |
| Chronicling America | Selected U.S. newspaper pages through 1963 | Initial 20-second Clark Allis request timed out. A full-text page request with a 55-second limit returned 16 leads; their identities remain unreviewed. The script checks the archive's effective query before retaining results. |
| U.S. Newspaper Directory | Title/holding discovery from 1690 onward | Use to find surviving titles for earlier New York/Massachusetts localities; a directory record is not full-text access. |
| Fulton History | New York and other historical newspapers | Public-index Misso search returned no verified family newspaper page. Direct collection search remains pending. |
| NARA AAD Army enlistment records | Army enlistments, approximately 1938-1946; incomplete coverage | Native Firefox successfully searched `DOYLE EARL` (8 results), `DOYLE EARLE` (0), and `DOYLE` with birth year 26 and New York residence code 23 (9). No secure Earl match. Two individual records were inspected; see S101 and the search receipts. Earlier web-reader failures remain surface-specific. |
| Funeral-home websites | Modern subject-specific obituaries | Seven matched personal obituary/death-notice citations are retained; other family mentions remain collateral evidence. The additional Otto Misso obituary is a scanned Journal-Register page. |

### Access observations and recovery

NARA's [Army enlistment search](https://aad.archives.gov/aad/fielded-search.jsp?dt=893&tf=F&cat=all)
opened in native Firefox after the web reader failed on the AAD root, category,
series and help-document routes. The integrated browser host was unavailable;
that did not prevent native Firefox access. Use the **NAME** field, match birth
year and residence, and inspect the returned individual record. The later
three-query review found no secure match for Earl Doyle. NARA's
[file guide](https://www.archives.gov/files/research/military/ww2/army-serial-number-merged-file.pdf)
distinguishes enlistment information from a full service record; unit and posting
questions may require other records.

The direct NYS request returned HTTP 403 with a JavaScript/cookie challenge.
The integrated browser host was unavailable, but native Firefox opened the
archive without login, returned three results for `"Antina Misso"`, and opened
the August 29, 1974 page PDF. That scan established Otto's own obituary (S45).
The other two hits, June 13, 1962 and July 21, 1975, remain leads.

This was an access-route limitation, not a paywall or evidence that the archive
was missing. Use [the archive search](https://www.nyshistoricnewspapers.org/),
enter a name in quotes, open a result, and select **PDF of this page**. If a
human-verification prompt appears, the operator must handle it in the browser.
Do not copy challenge tokens or cookies into a crawler. Scan downloaded files
with the [local scanner](../../../../../docs/research.md#scan-downloaded-issues).

The Library of Congress API accepts `q` for names and `dl=page` for page-level
full text. The observed `qs`/`ops` experiment returned the unfiltered collection
despite HTTP 200, so those parameters are not used. Query echo validation
protects against recording such a response as a completed name search.

Medina dates come from the library's
[digitization announcement](https://orleanshub.com/lee-whedon-announces-completion-of-newspaper-digitization-project/).
Use [Lee-Whedon's newspaper links](https://leewhedon.org/digital-resources/) and
the [New York State Library holdings inventory](https://nysl.nysed.gov/nysnp/all/437)
for title changes and microfilm locations. The library also lists a licensed
news database; access eligibility was not established or used.

National scope follows the Library of Congress
[collection description](https://www.loc.gov/collections/chronicling-america/about-this-collection/)
and [newspaper research guide](https://guides.loc.gov/indentured-servants/newspapers).
These are selected surviving holdings, not every local or national newspaper.
Non-digitized records, OCR failures, missing issues and restricted collections
remain open gaps. Earlier Italian research needs John and Antina's towns of
origin before a meaningful local newspaper search can be scoped.
