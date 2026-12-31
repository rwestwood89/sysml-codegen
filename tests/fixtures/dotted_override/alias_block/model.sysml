package alias_block {
    private import ScalarValues::*;
    calc def Twice { in v : Real; return r : Real = 2.0 * v; }
    part def Inner { attribute sourceValue : Real = 9.0; attribute x : Real default sourceValue; }
    part def Host {
        attribute q : Real = 8.0;
        part inner : Inner;
        calc t : Twice { in v = inner.x; }
    }
    part h : Host { part :>> inner { :>> x = 5.0; } }
}
