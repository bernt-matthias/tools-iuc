# DTD referenced by NCBI ELink documents

`elink.dtd` is the NCBI ELink DTD, fetched verbatim from
<https://eutils.ncbi.nlm.nih.gov/eutils/dtd/20101123/elink.dtd>. It is byte
identical to `eLink_101123.dtd`, which Biopython already ships: NCBI kept the
revision and renamed the file, so Biopython's copy can no longer be found under
the name the DOCTYPE in a current ELink response asks for.

Biopython resolves that name from its own `Bio/Entrez/DTDs` directory, then from
the `~/.config/biopython` cache, and otherwise downloads it — which makes parsing
any ELink document depend on reaching NCBI, even when the document came from a
local file or from `fixtures/`. `eutils.py` points Biopython's local DTD
directory at this directory so the lookup succeeds here first; Biopython's own
directory and the user cache remain the fallbacks.
