# A project of its own, as examples/postgres is, so `/db` can require the
# database packages without making them dependencies of iyi-web. `replace`
# builds iyi-web from this checkout.
module bench-compare-iyiweb

require github.com/sdogruyol/iyi-web v0.10.0 as web
require github.com/iyilang/db v0.6.0 as db
require github.com/iyilang/pg v0.6.0 as pg

replace github.com/sdogruyol/iyi-web => ../../..
