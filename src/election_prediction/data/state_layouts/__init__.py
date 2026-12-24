"""States whose official release format changed between 2024 and 2026.

One module per state, each registering three things:

* ``@register_historical(ST)`` — parser for the 2024-format release, which must reproduce
  the certified 2024 result exactly (``state_extraction.reconcile``);
* ``@register(ST)`` — parser for the 2026-format release, cross-checked race by race
  against the state's own separately published summary (``state_extraction.cross_check``);
* ``@state_fetchers.register(ST)`` — honest-client fetcher for the 2026 release.

Later modules are states whose one parser reads both years' release: they register only
``@register(ST)``, tested on the state's 2024 release where an honest client could fetch
it, and are fed from the manual inbox until a fetcher exists. Nevada's reads two layouts: its results
page was tested on 2024, its official abstract was compared with county documents. Four modules register no
parser: ``bpro_results`` (the results page New Mexico and South Dakota share),
``mo_county`` (a second Missouri layout that ``state_parsers.missouri`` hands over to),
``wi_county`` (a second Wisconsin layout that ``state_parsers.wisconsin`` hands over to) and
``me_rcv`` (Maine's ranked-choice summary report, which ``me`` reads beside a workbook).

Importing this package registers every state module in it.
"""

import importlib
import pkgutil

for _module in pkgutil.iter_modules(__path__):
    importlib.import_module(f"{__name__}.{_module.name}")
