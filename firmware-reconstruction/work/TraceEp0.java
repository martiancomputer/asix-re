import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import java.io.PrintWriter;

public class TraceEp0 extends GhidraScript {
    public void run() throws Exception {
        var d = new DecompInterface();
        d.openProgram(currentProgram);
        try (var out = new PrintWriter(getScriptArgs()[0])) {
            for (int offset : new int[]{0x1044b,0x10724,0x10610,0x10700}) {
                var a = toAddr(offset);
                disassemble(a);
                var f = getFunctionAt(a);
                if (f == null) f = createFunction(a, "ep0_candidate_" + Integer.toHexString(offset));
                out.println("TARGET " + a);
                var refs = getReferencesTo(a);
                for (var r : refs) out.println("REF " + r.getFromAddress() + " " + r.getReferenceType());
                if (f == null) continue;
                var instructions = currentProgram.getListing().getInstructions(f.getBody(), true);
                while (instructions.hasNext()) {
                    var i = instructions.next();
                    out.println(i.getAddress() + " " + i);
                }
                var result = d.decompileFunction(f, 20, monitor);
                if (result.decompileCompleted()) out.println(result.getDecompiledFunction().getC());
            }
        } finally {
            d.dispose();
        }
    }
}
