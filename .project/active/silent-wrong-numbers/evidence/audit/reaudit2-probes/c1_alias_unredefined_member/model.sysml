// Re-audit probe: rack2 changes a's power by a dotted override (no redefinition of a), so rack2::a still names Rack::a. rack1 lists (ra, rb) with aliases for rack2::a, rack2::b. Under KerML a qualified name names the feature Rack::a, which in rack1 is rack1's own a, so 35; a modeller may have meant rack2's (60 + 20 = 80). Either 35 or a refusal is acceptable; 80 is not built by any route.
package c1 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2];
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        attribute total : Real = sum(servers.power);
    }
    part rack2 : Rack { :>> a.power = 60.0; }
    alias ra for rack2::a;
    alias rb for rack2::b;
    part rack1 : Rack { part :>> servers = (ra, rb); }
}
