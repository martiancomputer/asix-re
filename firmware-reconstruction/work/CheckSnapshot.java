import ghidra.app.script.GhidraScript;
import java.io.PrintWriter;

public class CheckSnapshot extends GhidraScript {
    public void run() throws Exception {
        var start = currentProgram.getMemory().getMinAddress();
        if (!disassemble(start)) throw new IllegalStateException("Disassembly failed");
        long bytes = 0;
        try (var out = new PrintWriter(getScriptArgs()[0])) {
            var instructions = currentProgram.getListing().getInstructions(start, true);
            while (instructions.hasNext()) {
                var i = instructions.next();
                out.println(i.getAddress() + " " + i);
                bytes += i.getLength();
            }
            if (bytes != 73) throw new IllegalStateException("Undecoded stub bytes: " + bytes);
            out.println("PASS: all 73 stub bytes decoded");
        }
    }
}
