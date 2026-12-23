import ghidra.app.script.GhidraScript;
import java.io.PrintWriter;
public class FlagTrace extends GhidraScript {
    public void run() throws Exception {
        String name = currentProgram.getName();
        int[][] sites = switch (name) {
            case "v4.bin" -> new int[][]{{0x6d0a,0x6d4d},{0x6d69,0x6d7e},{0xb559,0xb574},{0x6588,0x65ad},{0xea89,0xea92},{0x214a,0x2179}};
            case "v6.bin" -> new int[][]{{0x843c,0x8484},{0x84a0,0x84b5},{0xf75b,0xf775},{0xf986,0xf98d},{0x7ca6,0x7ccb},{0x12d5e,0x12d67},{0x28f0,0x291f}};
            default -> new int[][]{{0x7c23,0x7c67},{0x7c83,0x7c98},{0x1134a,0x11364},{0x11575,0x1157c},{0x749f,0x74c4},{0xc2bd,0xc2c6},{0x203b,0x206a}};
        };
        try (var out = new PrintWriter(getScriptArgs()[0]+"/"+name+".txt")) {
            var ranges = new java.util.ArrayList<int[]>(java.util.Arrays.asList(sites));
            int bit4 = name.equals("v4.bin") ? 0x10263 : name.equals("v6.bin") ? 0x10250 : 0x10da3;
            ranges.add(new int[]{bit4,bit4+38});
            for (var pair : ranges) {
                for (int pc=pair[0];pc<pair[1];) {
                    var a = toAddr(pc);
                    new ghidra.app.cmd.disassemble.DisassembleCommand(a,null,false).applyTo(currentProgram,monitor);
                    var ins=getInstructionAt(a);
                    if (ins==null) { out.println("unresolved "+a); break; }
                    out.println(a+" "+ins);
                    pc+=ins.getLength();
                }
            }
        }
    }
}
