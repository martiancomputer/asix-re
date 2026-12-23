import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;

public class AsixEntry extends GhidraScript {
    public void run() throws Exception {
        for (int offset : new int[] {0x0e39, 0x2531, 0x42b1, 0x42b8, 0x457b, 0x128db, 0x12d30}) {
            dump(offset);
        }
    }

    private void dump(int offset) throws Exception {
        var entry = toAddr(offset);
        disassemble(entry);
        var function = getFunctionAt(entry);
        if (function == null) {
            function = createFunction(entry, "asix_" + Integer.toHexString(offset));
        }
        var decompiler = new DecompInterface();
        try {
            decompiler.openProgram(currentProgram);
            var result = decompiler.decompileFunction(function, 30, monitor);
            if (!result.decompileCompleted()) {
                throw new IllegalStateException(result.getErrorMessage());
            }
            System.out.println("/* Payload offset 0x" + Integer.toHexString(offset) + " */");
            System.out.println(result.getDecompiledFunction().getC());
        } finally {
            decompiler.dispose();
        }
    }
}
