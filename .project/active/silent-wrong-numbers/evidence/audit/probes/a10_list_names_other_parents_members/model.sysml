// Audit probe: rack1's list names rack2's named members (same slots as rack1's own). The list says rack1.servers are rack2's parts (15 + 50 = 65); rack1's own a and b also subset servers, so the model is over-full. Expected: refused, never a silent build.
package a10 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2];
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        attribute total : Real = sum(servers.power);
    }
    part rack2 : Rack { part :>> b { :>> power = 50.0; } }
    part rack1 : Rack { part :>> servers = (rack2.a, rack2.b); }
}
