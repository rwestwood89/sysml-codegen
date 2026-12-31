// Re-audit probe: the list names rack2's redefined members by qualified name (rack2::a, rack2::b). Expected: refused (not bare names).
package b6 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2];
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        attribute total : Real = sum(servers.power);
    }
    part rack2 : Rack {
        part :>> a { :>> power = 60.0; }
        part :>> b { :>> power = 50.0; }
    }
    part rack1 : Rack { part :>> servers = (rack2::a, rack2::b); }
}
