import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import java.io.PrintWriter;
import java.util.HashSet;

public class TraceUsb extends GhidraScript {
    public void run() throws Exception {
        var seen = new HashSet<ghidra.program.model.address.Address>();
        var decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        try (var out = new PrintWriter(getScriptArgs()[0])) {
            for (int address : new int[]{0x7451,0x74a1,0x132d5,0x199a,0x2042,0x2177,0x23b2,0x2427,0x24e7,0x418f,0x4b81,0x4f4f,0x4f83,0x5a2a,0x5a3d,0x5a53,0x5a68,0xa51b,0xa5e2,0xdfaf,0xdfbe,0xf22c,0xf248,0xf5bc,0xf655,0xf7a7,0xf82a,0xf847,0x10573,0x12dbf,0xe15c}) {
                var a = toAddr(address);
                var f = getFunctionContaining(a);
                out.println("QUERY " + a + " OWNER " + (f == null ? "UNKNOWN" : f.getEntryPoint()));
                if (f == null) {
                    disassemble(a);
                    f = createFunction(a, "candidate_" + Integer.toHexString(address));
                }
                if (f == null || !seen.add(f.getEntryPoint())) continue;
                out.println("FUNCTION " + f.getEntryPoint());
                var instructions = currentProgram.getListing().getInstructions(f.getBody(), true);
                while (instructions.hasNext()) {
                    var i = instructions.next();
                    out.println(i.getAddress() + " " + i);
                }
                var result = decompiler.decompileFunction(f, 30, monitor);
                if (result.decompileCompleted()) out.println(result.getDecompiledFunction().getC());
            }
        } finally {
            decompiler.dispose();
        }
    }
}
