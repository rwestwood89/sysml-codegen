// Re-audit probe: bare names that are aliases of rack2's own redefined members (rack2::a, rack2::b). By the list, rack1's servers are rack2's parts (60 + 50 = 110); rack1's own a and b give 35. Expected: refused.
package b3 {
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
    alias ra for rack2::a;
    alias rb for rack2::b;
    part rack1 : Rack { part :>> servers = (ra, rb); }
}
