package Meter {
    private import ScalarValues::*;
    part def Store { attribute x : Real default 3.0; }
    constraint def Bound { in a : Real; in b : Real default 5.0; a < b }
    part left : Store;
    part right : Store { :>> x = 12.0; }
    assert constraint test : Bound { in u redefines a = left.x; in :>> a = right.x; }
}
