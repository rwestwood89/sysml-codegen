package SK {
    private import ScalarValues::*;
    calc def Sub { in pi : Real default 3.0; in b : Real; return r : Real = pi - b; }
    part plant {
        attribute small : Real = 1.0;
        calc diff : Sub { in :>> b = small; }
        attribute result : Real = diff.r;
    }
}
