#!/usr/bin/env python
"""Rehearse per-state extraction against each state's own 2024 official release.

    python scripts/test_state_extraction.py --input-dir <downloads> --as-of 2026-10-30

For each configured state whose release could be downloaded, this preserves the files as
an immutable raw snapshot with a manifest, runs the state's registered parser, and
reconciles the result race by race with the certified 2024 returns. For states whose
sites refuse automated clients it records the blocker and the official files an operator
must fetch by hand. It never disables certificate checks or evades a block.

Writes ``reports/extraction_rehearsal_<as_of>/`` and updates
``data/reference/results_sources_2026.csv``: ``parser_tested_2024`` only for a passed
reconciliation (naming its report), and ``download_access`` from what was observed.
A rerun with ``--states`` for the same ``--as-of`` replaces only those states in
``summary.json``. Where a state's layout reads the election year its file prints, a
2024 file that prints another year fails the state.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, "src")

from election_prediction.data import (
    results_sources,  # noqa: E402
    state_layouts,  # noqa: E402,F401  (registers the per-state layout modules)
    state_parsers,  # noqa: E402,F401  (registers parsers)
)
from election_prediction.data import state_extraction as se  # noqa: E402
from election_prediction.data.manifest import SourceManifest, sha256_file  # noqa: E402
from election_prediction.data.privacy import PrivacyTier  # noqa: E402
from election_prediction.data.state_layouts import me_rcv  # noqa: E402

RAW_SOURCE = "state_results_rehearsal_2024"
#: The election every rehearsed file is from; a file that prints another year fails.
REHEARSAL_YEAR = 2024

# What each state's 2024 release looked like to an honest client from this machine on
# 2026-10-29/30 (Canadian egress; WebFetch from a US egress agreed where tried).
STATES: dict[str, dict] = {
    # Added 2026-11-12 from the second research pass (fetch logs under the scratch
    # extraction directory); the 15 tested states each have a 2026 fetcher.
    **{
        "WV": {
            "access": "automated_ok",
            "files": ["WV_2024_*summary.zip"],
            "source": "https://results.enr.clarityelections.com/WV/122766/356048/reports/summary.zip",
            "release_page": "https://results.enr.clarityelections.com/WV/122766/web.345435/#/summary (linked "
            "from "
            "https://sos.wv.gov/elections/election-data/historical-election-results-and-turnout)",
            "official": "official (banner 'Official Results'; websiteupdatedat 12/18/2024 8:58:00 AM EST)",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "UT": {
            "access": "automated_ok",
            "files": ["UT_2024_export-*.json"],
            "source": "https://electionresults.utah.gov/cdn/results/Utah/export-general11052024.json",
            "release_page": "https://electionresults.utah.gov/results/public/Utah/elections/general11052024",
            "official": "official (isOfficialResults=true; lastUpdated 2024-11-22T22:37:41Z; export regenerated "
            "2025-11-04)",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "VT": {
            "access": "automated_ok",
            "files": ["VT_2024_ENR_federal*.json"],
            "source": "https://static.electionresults.vermont.gov/elections/67a35c79-05a2-4ae3-a77d-97812256188b-f-20260611153112.json",
            "release_page": "https://electionresults.vermont.gov/ (GENERAL ELECTION 2024-11-05, guid "
            "67a35c79-05a2-4ae3-a77d-97812256188b)",
            "official": "official (isOfficial=true; lastUpdatedDate 06/11/2026 03:31 PM; carries an election "
            "note on a Bennington state-senate correction)",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "WY": {
            "access": "automated_ok",
            "files": ["WY_2024_*Results.zip"],
            "source": "https://sos.wyo.gov/Elections/Docs/2024/Results/General/2024_Wyoming_General_Results.zip",
            "release_page": "https://sos.wyo.gov/Elections/Docs/2024/2024GeneralResults.aspx",
            "official": "official/certified",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "MN": {
            "access": "automated_ok",
            "files": ["MN_2024_*.txt"],
            "source": "https://electionresultsfiles.sos.mn.gov/20241105/USHouseCty.txt",
            "release_page": "https://electionresults.sos.mn.gov/ (2024 General media files)",
            "official": "certified (post-canvass; Last-Modified 2024-12-19)",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "SC": {
            "access": "automated_ok",
            "files": ["SC_2024_*summary.zip"],
            "source": "https://www.enr-scvotes.org/SC/122436/359624/reports/summary.zip",
            "release_page": "https://www.enr-scvotes.org/SC/122436/web.345435/#/summary ('2024 General "
            "Election')",
            "official": "certified/final (ENR archived; detail.xml Timestamp '7/30/2025 10:46:52 AM EDT')",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "LA": {
            "access": "automated_ok",
            "files": ["LA_2024_*ByParish*.csv"],
            "source": "https://voterportal.sos.la.gov/ElectionResults/ElectionResults/Data?blob=20241105/csv/ByParish_67171.csv",
            "release_page": "https://voterportal.sos.la.gov/graphical (election 11/05/2024, PKElectionID 331)",
            "official": "certified (ResultsOfficial='1'); WriteTime 2026-01-10",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "GA": {
            "access": "automated_ok",
            "files": ["GA_2024_TotalVotes.xlsx"],
            "source": "https://results.sos.ga.gov/cdn/results/09378a07-e6cf-4f66-be7c-ca4aa534f99a/Total%20Votes%20Results_3675bf50-5eeb-4407-b538-c04b909ccd08.xlsx",
            "release_page": "https://results.sos.ga.gov/results/public/Georgia/elections/2024NovGen",
            "official": "CERTIFIED/OFFICIAL (isOfficialResults=true)",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "VA": {
            "access": "automated_ok",
            "files": ["VA_2024_ElectionResults.csv"],
            "source": "https://enr.elections.virginia.gov/cdn/results/d2c804ee-4ec2-46bb-91d7-5b41526eab03/Election%20Results_e5b689ae-a931-4b8a-a5f7-7392e9571c61.csv",
            "release_page": "https://enr.elections.virginia.gov/results/public/virginia/elections/2024NovemberGeneral",
            "official": "OFFICIAL/CERTIFIED (isOfficialResults=true)",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "CO": {
            "access": "automated_ok",
            "files": ["CO_2024_detailxml.zip"],
            "source": "https://results.enr.clarityelections.com/CO/122598/367167/reports/detailxml.zip",
            "release_page": "https://results.enr.clarityelections.com/CO/122598/ (EID 122598 '2024 General'); "
            "certified abstract: "
            "https://www.coloradosos.gov/pubs/elections/Results/Archives.html -> 2023-2024 "
            "Biennial abstract",
            "official": "Clarity ENR final (re-published 11/25/2025, after state certification 2024-12-06; not "
            "itself labeled 'certified'); Biennial Abstract PDF = official certified results "
            "(General Election from p.103)",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
            # The 2026 capture reads the certified abstract, which this 2024 file does not test.
            "tests_2026_source": False,
        },
        "PA": {
            "access": "automated_ok",
            "files": ["PA_2024_*.csv"],
            "source": "POST https://www.electionreturns.pa.gov/api/Reports/GenerateReport "
            'body={"ElectionID":105,"ElectionsubType":"G","OfficeIds":[1,2,11],"RetOfficeIds":[],"PartyIds":[],"DistrictIds":[],"CandidateIds":[],"CountyIds":[],"ReferendumIds":[],"ReferendumDetailIds":[],"ExportType":"C","ReportType":"C","FileName":"Official"}',
            "release_page": "https://www.electionreturns.pa.gov/ReportCenter/Reports (ElectionID 105 '2024 "
            "Presidential Election')",
            "official": "OFFICIAL (ElectionStatus='O')",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
            # The site has answered the research client with a challenge since 2026-11-20.
            "catalog_access": "blocked_manual_download",
        },
        "AR": {
            "access": "automated_ok",
            "files": ["AR_2024_general_tally_*.json"],
            "source": "https://enr-results-api.totalresults.com/Contest/GetContestResults?cId=arkansas&electionID=1846&contestType=FED",
            "release_page": "https://arkansas.tally-enr.com/#election=1846 ; "
            "https://www.sos.arkansas.gov/elections/research/election-results",
            "official": "certified/official: Tally isOfficial=true, versionID v1-1, lastUpdated 2025-12-16 "
            "(legacy archive). SOS precinct XLSX is the certified precinct file.",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "DE": {
            "access": "automated_ok",
            "files": ["DE_2024_general_statewide_opendata.csv"],
            "source": "https://data.delaware.gov/resource/4hbv-7brf.csv?electiondate=2024-11-05T00:00:00.000",
            "release_page": "https://elections.delaware.gov/reports/GE2024.html (archive 'Results Report')",
            "official": "official: report shows 'OFFICIAL RESULTS', 'Data as of 11/12/2024 12:59:37'; open-data "
            "xmlreporttime 2024-11-12T12:59:37.",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "IN": {
            "access": "automated_ok",
            "files": ["IN_2024_*AllOfficeResults.csv"],
            "source": "https://enr.indianavoters.in.gov/archive/2024General/download/AllOfficeResults.csv",
            "release_page": "https://enr.indianavoters.in.gov/archive/2024General/index.html (same ENR app, "
            "archived; pattern follows the SOS-linked "
            "https://enr.indianavoters.in.gov/archive/2020General/index.html)",
            "official": "certified: archive settings.json Certified='T', VersionCode 20241213_160047, WriteTime "
            "2025-04-17T18:32:33",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "HI": {
            "access": "automated_ok",
            "files": ["HI_2024_*summary.txt"],
            "source": "https://files.hawaii.gov/elections/files/results/2024/General/summary.txt",
            "release_page": "https://elections.hawaii.gov/election-results/ (2024 General section: 'Certified "
            "Reports' / 'Certified Text Files', Last Updated November 27, 2024 10:15 am)",
            "official": "certified; statewide PDF 'SUMMARY REPORT Final', printed 11/13/2024 06:51:06 pm",
            "note": "2026 fetcher in data/state_fetchers.py; tested 2026-11-12.",
        },
        "KY": {
            "access": "blocked_manual_download",
            "blocker": "Azure firewall 403 / state board anti-scraping page on elect.ky.gov and vrsws.sos.ky.gov",
            "official_files": [],
            "urls_verified": False,
            "note": "Found 2026-11-12 by honest-client probe; manual browser download needed.",
        },
        "NY": {
            "access": "blocked_manual_download",
            "blocker": "Cloudflare challenge on all three state hosts",
            "official_files": [],
            "urls_verified": False,
            "note": "Found 2026-11-12 by honest-client probe; manual browser download needed.",
        },
        "NV": {
            "access": "blocked_manual_download",
            "blocker": "Imperva JavaScript challenge on silverstateelection.nv.gov and nvsos.gov",
            "official_files": [],
            "urls_verified": False,
            "note": "Found 2026-11-12 by honest-client probe; manual browser download needed.",
        },
        "OK": {
            "access": "blocked_manual_download",
            "blocker": "HTTP 403 on results.okelections.us",
            "official_files": [],
            "urls_verified": False,
            "note": "Found 2026-11-12 by honest-client probe; manual browser download needed.",
        },
        "FL": {
            "access": "automated_ok",
            # The 2026 site (floridaelectionwatch.gov) refuses the research client; only
            # the legacy 2024 site serves it. The catalog records the 2026 access.
            "catalog_access": "blocked_manual_download",
            "files": ["FL_2024_general_ResultsExtract_official.txt"],
            "source": "https://results.elections.myflorida.com/ResultsExtract.Asp",
            "release_page": "https://results.elections.myflorida.com/downloadresults.asp?"
            "ElectionDate=11/5/2024&DATAMODE=",
            "official": "official (the page's own download form posts OfficialResults=Y)",
            "note": "Tested 2026-11-25. Same tab-delimited layout as the 2026 file from Florida "
            "Election Watch (contest column OfficeDesc in 2024, RaceName in 2026). CD20 was "
            "unopposed in 2024 and has no rows; unopposed candidates are not on the ballot.",
        },
        "KS": {
            "access": "blocked_manual_download",
            "blocker": "Cloudflare 403 on ent.sos.ks.gov (2026), apparently geographic",
            "official_files": [],
            "urls_verified": False,
            "note": "Found 2026-11-12 by honest-client probe; manual browser download needed.",
        },
        "NM": {
            "access": "blocked_manual_download",
            "blocker": "F5 403 on electionresults.sos.nm.gov (2026)",
            "official_files": [],
            "urls_verified": False,
            "note": "Found 2026-11-12 by honest-client probe; manual browser download needed.",
        },
        "RI": {
            "access": "blocked_manual_download",
            "blocker": "HTTP 403 on elections.ri.gov (2026)",
            "official_files": [],
            "urls_verified": False,
            "note": "Found 2026-11-12 by honest-client probe; manual browser download needed.",
        },
    },
    "MA": {
        "access": "automated_ok",
        "files": ["MA_2024GE_*_by_town.csv"],
        "source": "https://electionstats.state.ma.us/elections/download/<election_id>/precincts_include:0/",
        "release_page": "https://electionstats.state.ma.us/elections/search/year_from:2024/year_to:2024/stage:General",
        "official": "Certified (linked by the Secretary of the Commonwealth as certified results)",
        "note": "sec.state.ma.us is behind an Imperva bot wall; electionstats.state.ma.us is not. "
        "Certified results post weeks after the election; election night has no state feed here.",
    },
    "WI": {
        "access": "automated_ok",
        "files": ["WardbyWard_byCD_*.xlsx"],
        "source": "https://elections.wi.gov/sites/default/files/documents/WardbyWard_byCD_20241105.xlsx",
        "release_page": "https://elections.wi.gov/election-result/2024-general-election-results",
        "official": "Certified canvass, 2024-11-29 (Canvass_Congress.pdf, Canvass_Senate.pdf)",
        "note": "HTML pages sit behind a Cloudflare challenge but /sites/default/files/documents/ "
        "files download. WEC publishes no statewide election-night feed; the canvass follows "
        "certification. File-name suffixes (_0, _1) can change on re-upload.",
    },
    "MO": {
        "access": "automated_ok",
        "files": ["2024GeneralElection.pdf"],
        "source": "https://www.sos.mo.gov/CMSImages/ElectionResultsStatistics/2024GeneralElection.pdf",
        "release_page": "https://www.sos.mo.gov/elections/s_default",
        "official": "Certified canvass returns, announced 2024-12-05 (PDF, text layer)",
        "note": "sos.mo.gov answers the honest research user agent (200) but refuses curl's default "
        "(403); enr.sos.mo.gov (election-night) is behind a Cloudflare challenge. Parser checks "
        "that candidate votes sum to each printed contest total.",
    },
    "MT": {
        "access": "automated_ok",
        "files": ["mt_*_Statewide_Results.xlsx"],
        "source": "https://electionresults.mt.gov/ResultsExport.aspx?eid=450002785",
        "release_page": "https://electionresults.mt.gov/ResultsExport.aspx?eid=450002785",
        "official": "Results-site export labelled 'Unofficial' (last updated 2024-12-19, after the "
        "canvass); the certified canvass PDF sits behind a Cloudflare-challenged page",
        "note": "sosmt.gov and the results root are Cloudflare-challenged; the export page works and "
        "the workbook is fetched by posting back the page's own form fields "
        "(__EVENTTARGET=ctl00$MainContent$Statewide), the request a browser click makes. The file "
        "embeds a download timestamp, so its hash changes on every fetch. Never mark a snapshot "
        "certified from this file; certification must come from the canvass.",
    },
    "NC": {
        "access": "automated_ok",
        "files": ["results_pct_*.zip"],
        "source": "https://dl.ncsbe.gov/ENRS/2024_11_05/results_pct_20241105.zip",
        "release_page": "https://www.ncsbe.gov/results-data/election-results/historical-election-results-data",
        "official": "NCSBE published precinct results (original administrative precincts), certified canvass",
        "note": "Same file the registered nc_official_precinct_returns source holds. The 2026 file "
        "(ENRS/2026_11_03/results_pct_20261103.zip) downloads with the honest client; it is updated "
        "in place until certification, so preserve each retrieval.",
        # The 2026 capture reads the certified contest abstract, which this file does not test.
        "tests_2026_source": False,
    },
    "MI": {
        "access": "blocked_manual_download",
        "blocker": "mielections.us refuses connections (timeouts here and from a separate fetcher); all of "
        "michigan.gov returns Akamai 403",
        "official_files": [],
        "urls_verified": False,
        "note": "No 2024 official file URL could be confirmed. Certification 2024-11-22 per search snippet.",
    },
    "NH": {
        "access": "blocked_manual_download",
        "blocker": "www.sos.nh.gov returns Akamai 403 (sos.nh.gov 503), including from a separate fetcher",
        "official_files": ["https://www.sos.nh.gov/2024-general-election-results"],
        "urls_verified": False,
        "note": "Town-level Excel per congressional district (to be summed); file URLs not confirmed.",
    },
    "OH": {
        "access": "blocked_manual_download",
        "blocker": "Cloudflare managed challenge (403) on every path, static files included",
        "official_files": [
            "https://www.ohiosos.gov/globalassets/elections/2024/gen/official/statewide-race-summary.xlsx",
            "https://www.ohiosos.gov/globalassets/elections/2024/gen/official/statewide-races-precint-level.xlsx",
        ],
        "urls_verified": False,
        "note": "URLs found via Internet Archive snapshots of the release page; layout not inspected.",
    },
    "TN": {
        "access": "blocked_manual_download",
        "blocker": "CloudFront 'Request blocked' (403) on the site and file host; may be geographic",
        "official_files": [
            "https://sos-prod.tnsosgovfiles.com/s3fs-public/document/20241105AllbyPrecinct.xlsx",
        ],
        "urls_verified": False,
        "note": "Retest from a U.S. network before treating the block as final.",
    },
    "AK": {
        "access": "blocked_manual_download",
        "blocker": "AWS WAF captcha (HTTP 405) on every path; server also omits its intermediate "
        "TLS certificate, which causes the Python certificate error (use a full trust store; "
        "never disable verification)",
        "official_files": [
            "https://www.elections.alaska.gov/results/24GENR/ElectionSummaryReport.pdf",
            "https://www.elections.alaska.gov/results/24GENR/RCV-USRep.pdf",
        ],
        "urls_verified": False,
        "note": "Ranked-choice: capture first round and final round separately (election_round).",
    },
    "AZ": {
        "access": "blocked_manual_download",
        "blocker": "Cloudflare managed challenge (403) on azsos.gov, apps.azsos.gov, results.arizona.vote",
        "official_files": [
            "https://apps.azsos.gov/election/2024/ge/canvass/202411GeneralElectionCanvass-<County>.pdf",
        ],
        "urls_verified": False,
        "note": "The signed statewide canvass, a PDF from a browser, was read on 2026-12-23 with its own "
        "reader (reports/extraction_cross_check_2026-12-23/AZ.json). No 2024 file exists in the 2026 layout.",
        "tests_2026_source": False,
    },
    "ME": {
        "access": "blocked_manual_download",
        "blocker": "CloudFront 'Request blocked' (403) on maine.gov and www11.maine.gov",
        "official_files": [
            "https://www.maine.gov/sos/elections-voting/election-results-data/election-results-2024",
        ],
        "urls_verified": False,
        "note": "Town-level tabulations (Excel) need summing; CD2 is ranked-choice: keep first-choice "
        "and final-round results as separate rounds.",
    },
}

# Added 2026-12-21. Over a United States egress these hosts answered the honest research
# client, so the entries below supersede the blocked ones above for KS, NM and AK, and
# Missouri gains its second layout. Files that print candidates' addresses are rehearsed
# from address-free renditions (NJ text layer, CT lookup file); the originals are not kept.
STATES.update(
    {
        "AK": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["ElectionSummaryReport.pdf"],
            "source": "https://www.elections.alaska.gov/results/24GENR/ElectionSummaryReport.pdf",
            "release_page": "https://www.elections.alaska.gov/election-results/e/?id=24genr",
            "official": "official (page 'Results Status: Official'; the PDF prints 'OFFICIAL RESULTS')",
            "note": "The certified 2024 reference holds first-choice votes, and so does a capture: the "
            "votes are the summary's first choices, and the RCV Detailed Report gives only the winner "
            "of the final round. The summary report is what is reconciled here. The report's reader is "
            "checked by the report's own round totals; on the 2024 file it gives the final round "
            "164,861 to 156,985. The host refused a Canadian egress on 2026-10-29 and answered a "
            "United States one on 2026-12-21.",
        },
        "CT": {
            "access": "automated_ok",
            "files": ["ems_91_v80741_stateVotes_Electiondata.json", "ems_91_v80741_Lookupdata.*.json"],
            "source": "https://ctemspublic.tgstg.net/ng-app/data/election/91/80741/stateVotes_Electiondata.json",
            "sources": {
                "ems_91_v80741_Lookupdata.REDACTED-no-addresses.json": "https://ctemspublic.tgstg.net/"
                "ng-app/data/election/91/80741/Lookupdata.json"
            },
            "release_page": "https://ctemspublic.tgstg.net/",
            "official": "none printed (precincts reported 759 of 759; the JSON carries no status wording)",
            "note": "Lookup file rehearsed from a copy with the candidate-address key removed. The "
            "certified reference used to leave a candidate's cross-endorsement line out of the "
            "candidate's votes in districts 1, 3 and 5 (10,861, 5,018 and 8,931 votes). The reference "
            "is corrected from the state's official figures (data/reference/party_line_corrections.csv), "
            "and all six contests now match exactly.",
        },
        "IL": {
            "access": "automated_ok",
            "files": ["2024GEOfficialVote.pdf"],
            "source": "https://www.elections.il.gov/ElectionOperations/DownloadVoteTotals.aspx",
            "release_page": "https://www.elections.il.gov/ElectionOperations/ElectionVoteTotals.aspx",
            "official": "official (cover prints 'OFFICIAL CANVASS / General Election / November 5, 2024')",
            "note": "The download link carries a per-session token, so the form page is cited. Read in "
            "pypdf layout mode; checks are the printed plurality and percentages.",
        },
        "KS": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["2024-General-Election-Official-Vote-Totals.pdf"],
            "source": "https://sos.ks.gov/elections/24elec/2024-General-Election-Official-Vote-Totals.pdf",
            "release_page": "https://sos.ks.gov/elections/elections-statistics-data.html",
            "official": "official (header 'Kansas Secretary of State / 2024 General Election / Official Vote Totals')",
            "note": "Refused a Canadian egress on 2026-11-12 (apparently geographic); answered a "
            "United States one on 2026-12-21.",
        },
        "MO": {
            "access": "automated_ok",
            "files": ["2024GeneralElection.pdf"],
            "source": "https://www.sos.mo.gov/CMSImages/ElectionResultsStatistics/2024GeneralElection.pdf",
            "other_layouts": {
                "results_by_county": {
                    "files": ["ActualResults-November52024.pdf"],
                    "source": "https://www.sos.mo.gov/CMSImages/ElectionResultsStatistics/"
                    "ActualResults-November52024.pdf",
                }
            },
            "release_page": "https://www.sos.mo.gov/elections/s_default",
            "official": "Certified canvass returns, announced 2024-12-05 (PDF, text layer); the "
            "by-county PDF prints 'OFFICIAL RESULTS' on every page",
            "note": "sos.mo.gov answers the honest research user agent (200) but refuses curl's default "
            "(403); enr.sos.mo.gov (election-night) is behind a Cloudflare challenge. Two layouts, "
            "one registered parser: the Grand Totals PDF (candidates sum to each printed contest "
            "total) and the Results by County PDF, the only one posted for 2026 as of 2026-12-21 "
            "(county rows sum to each printed Total row).",
        },
        "NJ": {
            "access": "automated_ok",
            "files": ["NJ_2024_official_general_results_us_*.no-addresses.txt"],
            "source": "https://www.nj.gov/state/elections/assets/pdf/election-results/2024/"
            "2024-official-general-results-us-house.pdf",
            "sources": {
                "NJ_2024_official_general_results_us_senate.no-addresses.txt": "https://www.nj.gov/state/"
                "elections/assets/pdf/election-results/2024/2024-official-general-results-us-senate.pdf"
            },
            "release_page": "https://www.nj.gov/state/elections/election-information-2024.shtml",
            "official": "official (the PDFs print 'Official List', dated 12/05/2024)",
            "note": "The PDFs print each candidate's address, so the rehearsal reads the text layer "
            "with the name-and-address lines removed (state_layouts.nj.without_addresses); the same "
            "parser reads the PDFs directly and gives identical rows.",
        },
        "NM": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": [
                "nm_2024_general_federal_resultsSW_eid2882.html",
                "nm_2024_general_statewide_resultsSW_typeSW_eid2882.html",
            ],
            "source": "https://electionresults.sos.nm.gov/resultsSW.aspx?type=FED&map=CTY&eid=2882",
            "sources": {
                "nm_2024_general_statewide_resultsSW_typeSW_eid2882.html": "https://electionresults.sos.nm.gov/"
                "resultsSW.aspx?type=SW&map=CTY&eid=2882"
            },
            "release_page": "https://www.sos.nm.gov/sos-archive/election-results-archive/2024-election-results/",
            "official": "official (page header 'Official Results', last updated 5/30/2025)",
            "note": "In 2024 the U.S. Senate contest is on the statewide page, in 2026 on the federal "
            "page. Refused on 2026-11-12 (F5 403); answered a United States egress on 2026-12-21.",
        },
        "SD": {
            "access": "automated_ok",
            "files": ["sd_2024_general_statewide_resultsSW_eid684.html"],
            "source": "https://electionresults.sd.gov/resultsSW.aspx?type=SWR&map=CTY&eid=684",
            "release_page": "https://sdsos.gov/elections-voting/election-resources/election-history/default.aspx",
            "official": "unofficial (the page header still reads 'Unofficial Results' after the canvass)",
            "note": "The page was not updated after the 2024 state canvass: it shows 117,785 and "
            "303,479 where the canvass certified 117,818 and 303,630, inside the reconciliation "
            "tolerance. A capture from this page labels itself unofficial.",
            # The 2026 capture reads the signed State Canvass, which this 2024 page does not test.
            "tests_2026_source": False,
        },
        "OR": {
            "access": "automated_ok",
            "catalog_access": "automated_ok",
            "files": ["OR_2024-11-05_general_election_abstract_of_votes.pdf"],
            "source": "https://digitalcollections.library.oregon.gov/assets/downloadwiz/1418465",
            "release_page": "https://digitalcollections.library.oregon.gov/nodes/view/292513",
            "official": "none printed on the pages (every page is titled 'November 5, 2024, General "
            "Election Abstract of Votes'; the State Library of Oregon lists it as the Secretary of "
            "State's abstract of votes)",
            "note": "The Secretary of State's 2024 abstract, taken from the State Library of Oregon's "
            "depository copy: the Secretary of State's own results list is loaded by script and gave "
            "the research client no document link. Columns are matched to parties by position on "
            "the page, not by text order. There was no U.S. Senate contest in 2024, so the test "
            "covers the six House tables; the statewide table path is covered by unit tests only. "
            "The 2026 abstract is served to the research client at sos.oregon.gov/elections/Documents/"
            "statistics/2026-November-General-Election-Official-Results.pdf.",
        },
    }
)


# Added 2026-12-23. The operator saved these 2024 releases in a browser, because the hosts
# refuse the research client; Rhode Island's and Maine's files were fetched by it. They
# supersede the blocked entries above for ME, OH and TN.
OPERATOR = "Operator browser download, 2026-12-23: the host refuses the research client. "
OHIO_FILES = "https://publicfiles.ohiosos.gov/election-results/past-elections/2024/"
MAINE_LIBRARY = "https://lldc.mainelegislature.org/Open/Elections/Returns/2024/20241105/"
STATES.update(
    {
        "IA": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["summary.zip"],
            "source": "https://electionresults.iowa.gov//IA//122322/356043/reports/summary.zip",
            "release_page": "https://electionresults.iowa.gov/IA/122322/web.345435/",
            "official": "none printed in the export",
            "note": OPERATOR + "Four House contests; Iowa had no U.S. Senate contest in 2024.",
        },
        "ME": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["elec_20241105b.xlsx", "elec_20241105c.xlsx"],
            "source": MAINE_LIBRARY + "elec_20241105c.xlsx",
            "sources": {
                "elec_20241105b.xlsx": MAINE_LIBRARY + "elec_20241105b.xlsx",
                "elec_20241105n.pdf": MAINE_LIBRARY + "elec_20241105n.pdf",
            },
            "final_round": {
                "file": "elec_20241105n.pdf",
                "office": "us_house",
                "district_num": 2,
                "parties": {"Golden, Jared Forrest": "DEMOCRAT", "Theriault, Austin": "REPUBLICAN"},
            },
            "release_page": MAINE_LIBRARY,
            "official": "none printed (the Secretary of State's files, kept by the Maine State Law and "
            "Legislative Reference Library)",
            "note": "The Senate and District 1 rows come from the first-choice workbooks, the District 2 row "
            "from the last round of the ranked-choice report, because the certified reference holds the "
            "last round there. The District 2 first-choice workbook of 2024 was not found, so first "
            "choices are tested on the other two contests. The Senate differs by 16 and 96 votes, one "
            "town, inside the tolerance.",
        },
        "NY": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["2024-ge-results-certification.xlsx"],
            "source": "https://elections.ny.gov/system/files/documents/2024/12/2024-ge-results-certification.xlsx",
            "release_page": "https://elections.ny.gov/certified-november-5-2024-general-election-results-"
            "approved-12092024",
            "official": "first State Board certification, approved 2024-12-09 by the page address (the "
            "workbook prints no status word)",
            "note": OPERATOR + "The 26 House seats are exact. The Senate is within tolerance (371 and 576 "
            "votes): the Allegany, Nassau and Yates corrections of the later amended workbook, which the "
            "certified reference holds. The amended workbook is refused: its District 4 sheet does not add up.",
        },
        "KY": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["KY_2024_General_Election_Certification_as_Amended_on_December_9th_2024.pdf"],
            "source": "https://elect.ky.gov/results/2020-2029/Pages/2024.aspx",
            "release_page": "https://elect.ky.gov/results/2020-2029/Pages/2024.aspx",
            "official": "official (every title page prints 'Official 2024 General Election Results'; the words "
            "'Certification as Amended' are in the file's name only)",
            "note": OPERATOR + "The file came through chat without the browser's record of its address, so "
            "the results page is cited. Six House contests; Kentucky had no U.S. Senate contest in 2024. "
            "Parties are matched to votes by the place on the page. The 2026 file has the same layout.",
        },
        "MI": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["2024STATE_GENERAL_MI_CENR_BY_COUNTY.txt"],
            "source": "https://mvic.sos.state.mi.us/votehistory/",
            "release_page": "https://www.michigan.gov/sos/elections/election-results-and-data",
            "official": "official (the last line prints 'RESULTS: OFFICIAL')",
            "note": OPERATOR + "The file came through chat without the browser's record of its address, so "
            "the state's results pages are cited. The 2026 file has the same layout.",
        },
        "NH": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["2024-ge-congressional-district-1_3.xlsx", "2024-ge-congressional-district-2_4.xlsx"],
            "source": "https://www.sos.nh.gov/2024-general-election-results",
            "release_page": "https://www.sos.nh.gov/2024-general-election-results",
            "official": "none printed (the workbooks print no status word)",
            "note": OPERATOR + "Votes by town and city ward, added up. The files came through chat without "
            "the browser's record of their address, so the results page is cited. New Hampshire had no U.S. "
            "Senate contest in 2024. The reader's other table, the Senate summary by county, was tried on the "
            "2022 file: 332,490 and 275,631 votes, equal to the certified history.",
        },
        "NV": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["NV_2024_Results.pdf"],
            "source": "https://www.nvsos.gov/SOSelectionPages/results/2024StateWideGeneral/ElectionSummary.aspx",
            "release_page": "https://www.nvsos.gov/SOSelectionPages/results/2024StateWideGeneral/ElectionSummary.aspx",
            "official": "official (the page is headed '2024 Official Statewide General Election Results')",
            "note": "Operator's browser print of the results page, 2026-12-23: the host refuses the research "
            "client. The page prints no parties, so those of 2024 come from the certified history and the test "
            "proves the votes only. The 2026 capture reads the state's official abstract of votes, a different "
            "layout, which this file does not test; its record is "
            "reports/extraction_cross_check_2026-12-23/NV.json.",
            "tests_2026_source": False,
        },
        "OH": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["statewide-race-summary.xlsx"],
            "source": OHIO_FILES
            + "General%20Election:%20November%205,%202024/group1/statewide-race-summary.xlsx",
            "release_page": "https://data.ohiosos.gov/portal/past-election-results",
            "official": "official (every contest sheet is headed 'Official Canvass')",
            "note": OPERATOR + "The 2026 workbook has the same layout; its figures equal the certified "
            "canvass of December 6, 2026, a separate document.",
        },
        "OK": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["20241105_CountyResults_csv.zip"],
            "source": "https://results.okelections.gov/OKER/?elecDate=20241105",
            "release_page": "https://results.okelections.gov/OKER/?elecDate=20241105",
            "official": "none printed in the export",
            "note": OPERATOR + "The page builds the export in the browser, so the page is cited. District 3 "
            "was unopposed and not on the ballot.",
        },
        "RI": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["Gen24SummaryReport.pdf"],
            "source": "https://elections.ri.gov/sites/g/files/xkgbur756/files/2024-12/Gen24SummaryReport.pdf",
            "release_page": "https://elections.ri.gov/elections/previous-election-results",
            "official": "official (every page is headed 'OFFICIAL RESULTS / General Election 2024 / "
            "November 5, 2024')",
            "note": "The 2026 capture reads the Board's results application, a different layout, which this "
            "file does not test; its record is reports/extraction_cross_check_2026-12-23/RI.json.",
            "tests_2026_source": False,
        },
        "TN": {
            "access": "automated_ok",
            "catalog_access": "blocked_manual_download",
            "files": ["20241105AllbyPrecinct.xlsx"],
            "source": "https://sos-prod.tnsosgovfiles.com/s3fs-public/document/20241105AllbyPrecinct.xlsx",
            "release_page": "https://sos.tn.gov/elections/results",
            "official": "none printed (the workbook prints no status word)",
            "note": OPERATOR
            + "Precinct rows are added up; they agree with the state's Results by County PDF "
            "in all 1,902 county figures.",
        },
        "TX": {
            "access": "automated_ok",
            "files": ["OfficialCanvassReport.pdf"],
            "source": "https://results.texas-election.com/static/data/Reports/49664/OfficialCanvassReport.pdf",
            "release_page": "https://results.texas-election.com/races",
            "official": "official (every page is headed 'Official Canvass Report')",
            "note": OPERATOR + "Agrees with the County by County Canvass Report of the same page in all 592 "
            "contests.",
        },
    }
)


def final_round_row(state: str, rule: dict, path: Path) -> dict[str, object]:
    """The last round of a ranked-choice report as a race row, where the reference holds that round."""
    votes = me_rcv.read_summary(path).final_round.votes
    if set(votes) != set(rule["parties"]):
        raise SystemExit(f"{state}: {path.name} names {sorted(votes)}, expected {sorted(rule['parties'])}")
    candidates = pd.DataFrame([{"party": rule["parties"][name], "votes": n} for name, n in votes.items()])
    return se.from_candidates(
        candidates, state_po=state, office=rule["office"], district_num=rule["district_num"]
    )


def preserve(
    state: str, files: list[Path], as_of: str, source: str, sources: dict | None = None
) -> list[dict]:
    out = []
    for f in files:
        digest = sha256_file(f)
        target = Path(f"data/raw/source={RAW_SOURCE}/state={state}/sha256={digest}") / f.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(f, target)
        source_id = f"{RAW_SOURCE}_{state.lower()}_{digest[:12]}"
        if any(Path("data/manifests").glob(f"{source_id}__*.json")):
            # Same bytes already have a manifest: re-running must not add duplicates.
            out.append({"file": f.name, "sha256": digest, "raw_path": str(target)})
            continue
        manifest = SourceManifest.for_snapshot(
            raw_path=target,
            source_id=source_id,
            dataset_name=f.name,
            source_owner=f"{state} state election authority",
            source_url=(sources or {}).get(f.name, source),
            privacy_tier=PrivacyTier.PUBLIC_AGGREGATE,
            license_or_terms="Public official election results; cite the state authority.",
            permitted_use="Nonpartisan rehearsal of results extraction against certified history.",
            prohibited_use="No personal data; aggregate results only.",
            office_coverage=["us_house", "us_senate"],
            geography_coverage=["state", "district"],
            election_cycle="2024",
            owner="Alex Oswald (data steward)",
            acquisition_method="http_download",
            file_format=f.suffix.lstrip("."),
        )
        manifest.validation_status = "passed"
        manifest.write()
        out.append({"file": f.name, "sha256": digest, "raw_path": str(target)})
    return out


def printed_year_check(state: str, files: list[Path]) -> dict | None:
    """Whether ``files`` print the rehearsed election's year; ``None`` where nothing says.

    Relies on the state's printed-facts reader (``state_extraction.register_printed_facts``),
    the one the daily capture uses to refuse a file of another election: reading
    ``REHEARSAL_YEAR`` from the 2024 release is that reader's test. A state without a
    reader, or a file that prints no year, is not checked; a reader that cannot read a file
    its parser has just read fails the check.
    """
    names = [f.name for f in files]
    try:
        years = se.printed_facts(state, files).get("election_years")
    except ValueError as exc:
        return {"files": names, "passed": False, "error": str(exc)}
    if years is None:
        return None
    return {"files": names, "passed": years == {REHEARSAL_YEAR}, "election_years": sorted(years)}


def merged_summary(summary_path: Path, as_of: str, rerun: dict[str, dict]) -> dict:
    """This run's states laid over the summary already written for the same ``as_of``.

    A partial rerun (``--states``) replaces only the states it rehearsed: catalog rows of
    the other states cite this file as their evidence, so their entries have to stay in it.
    States are kept in the order of ``STATES``, as a full run writes them.
    """
    states: dict[str, dict] = {}
    if summary_path.is_file():
        previous = json.loads(summary_path.read_text())
        if previous.get("as_of") != as_of or not isinstance(previous.get("states"), dict):
            raise SystemExit(f"{summary_path}: not a rehearsal summary for {as_of}")
        states = previous["states"]
    states = {**states, **rerun}
    order = {state: i for i, state in enumerate(STATES)}
    ordered = sorted(states.items(), key=lambda item: order.get(item[0], len(order)))
    return {"as_of": as_of, "states": dict(ordered)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--input-dir", type=Path, required=True, help="<dir>/<STATE>/ holds each state's download"
    )
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--states", nargs="+", help="rehearse only these states (default: all configured)")
    args = ap.parse_args(argv)
    selected = {s.upper() for s in args.states} if args.states else set(STATES)
    if unknown := selected - set(STATES):
        raise SystemExit(f"not configured: {sorted(unknown)}")
    output = Path("reports") / f"extraction_rehearsal_{args.as_of}"
    output.mkdir(parents=True, exist_ok=True)
    certified = pd.read_parquet("data/gold/race_results.parquet")
    rerun: dict[str, dict] = {}

    for state, cfg in STATES.items():
        if state not in selected:
            continue
        entry = {k: v for k, v in cfg.items() if k not in {"files", "other_layouts", "sources"}}
        if cfg["access"] == "automated_ok":
            files = sorted({p for pat in cfg["files"] for p in (args.input_dir / state).glob(pat)})
            if not files:
                raise SystemExit(f"{state}: no files matching {cfg['files']} under {args.input_dir / state}")
            entry["preserved"] = preserve(state, files, args.as_of, cfg["source"], cfg.get("sources"))
            extracted = se.extract(state, files)
            if rule := cfg.get("final_round"):
                report = args.input_dir / state / rule["file"]
                entry["preserved"] += preserve(state, [report], args.as_of, cfg["source"], cfg.get("sources"))
                row = pd.DataFrame([final_round_row(state, rule, report)])
                extracted = pd.concat([extracted, row], ignore_index=True)
            rec = se.reconcile(extracted, certified, state=state, cycle=2024)
            rec.to_csv(output / f"reconciliation_{state}.csv", index=False)
            entry["reconciliation"] = se.summarize(rec)
            year_checks = [printed_year_check(state, files)]
            # A state whose one parser reads a second layout: each layout is its own release,
            # reconciled on its own, and every one of them has to pass.
            for label, other in cfg.get("other_layouts", {}).items():
                extra = sorted({p for pat in other["files"] for p in (args.input_dir / state).glob(pat)})
                if not extra:
                    raise SystemExit(f"{state}: no files matching {other['files']} for layout {label}")
                entry["preserved"] += preserve(state, extra, args.as_of, other["source"])
                rec = se.reconcile(se.extract(state, extra), certified, state=state, cycle=2024)
                rec.to_csv(output / f"reconciliation_{state}_{label}.csv", index=False)
                result = se.summarize(rec)
                entry.setdefault("other_layouts", {})[label] = result
                entry["reconciliation"]["passed"] = entry["reconciliation"]["passed"] and result["passed"]
                year_checks.append(printed_year_check(state, extra))
            # A file that prints another election's year is not this rehearsal's release,
            # whatever its votes reconcile to: the state fails.
            if printed := [check for check in year_checks if check is not None]:
                entry["printed_election_year"] = printed
                entry["reconciliation"]["passed"] = entry["reconciliation"]["passed"] and all(
                    check["passed"] for check in printed
                )
        rerun[state] = entry

    summary_path = output / "summary.json"
    summary = merged_summary(summary_path, args.as_of, rerun)
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")

    catalog = pd.read_csv(results_sources.CATALOG, dtype=str).fillna("")
    for column, default in (("download_access", "untested"), ("extraction_evidence", "")):
        if column not in catalog:
            catalog[column] = default
    # Only the states rehearsed in this run: the others keep the catalog row they have.
    for state, entry in rerun.items():
        i = catalog.index[catalog.state_po == state][0]
        catalog.loc[i, "download_access"] = entry.get("catalog_access", entry["access"])
        if entry.get("reconciliation", {}).get("passed") and entry.get("tests_2026_source", True):
            catalog.loc[i, "extraction_status"] = "parser_tested_2024"
            catalog.loc[i, "extraction_evidence"] = str(summary_path)
    catalog.to_csv(results_sources.CATALOG, index=False)
    results_sources.load_catalog()  # the gate re-checks what was just written

    lines = [
        f"# Extraction rehearsal ({args.as_of})",
        "",
        "| State | Access | Parser vs certified 2024 |",
        "|---|---|---|",
    ]
    for state, e in summary["states"].items():
        rec = e.get("reconciliation")
        result = (
            f"{'passed' if rec['passed'] else 'FAILED'}: {rec['status_counts']}"
            if rec
            else "not run (blocked)"
        )
        if any(not check["passed"] for check in e.get("printed_election_year", [])):
            result += f"; the file does not print {REHEARSAL_YEAR} as its election year"
        lines.append(f"| {state} | {e['access']} | {result} |")
    (output / "README.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
