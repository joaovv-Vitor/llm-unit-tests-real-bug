import sys

import pytest

# O setup legado avalia o fallback mesmo quando escolhe setswitchinterval.
if not hasattr(sys, "setcheckinterval"):
    sys.setcheckinterval = sys.setswitchinterval

raise SystemExit(pytest.main())
