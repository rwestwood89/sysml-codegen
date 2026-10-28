// Re-audit probe: the list sits in a nested part (sub) whose own type has no members named a or b, so bare a and b resolve outward to the enclosing rack's members, which share sub's collection slot only if typed alike. Expected: refused (names are not sub's members), never a build that sums rack's parts as sub's.
package b5 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Pool { part servers : Server[2]; attribute total : Real = sum(servers.power); }
    part def Rack :> Pool {
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        part sub : Pool { part :>> servers = (a, b); }
    }
    part rack : Rack;
}
