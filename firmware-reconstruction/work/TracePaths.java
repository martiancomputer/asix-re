import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.cmd.function.CreateFunctionCmd;
import java.io.PrintWriter;
import java.util.ArrayDeque;
import java.util.HashSet;

public class TracePaths extends GhidraScript {
    public void run() throws Exception {
        var queue = new ArrayDeque<ghidra.program.model.address.Address>();
        var visited = new HashSet<ghidra.program.model.address.Address>();
        queue.add(toAddr(0x0e39));
        var out = new PrintWriter(getScriptArgs()[0]);
        try {
            while (!queue.isEmpty() && visited.size() < 1500) {
                var address = queue.remove();
                if (!visited.add(address)) continue;
                new DisassembleCommand(address, null, true).applyTo(currentProgram, monitor);
                new CreateFunctionCmd(address).applyTo(currentProgram, monitor);
                var function = getFunctionAt(address);
                if (function == null) continue;
                out.println("FUNCTION " + address);
                var instructions = currentProgram.getListing().getInstructions(function.getBody(), true);
                while (instructions.hasNext()) {
                    var instruction = instructions.next();
                    if (instruction.getFlowType().isCall()) {
                        for (var target : instruction.getFlows()) {
                            out.println("CALL " + instruction.getAddress() + " -> " + target);
                            if (currentProgram.getMemory().contains(target)) queue.add(target);
                        }
                    }
                    if (instruction.getFlowType().isJump()) {
                        out.println("BRANCH " + instruction.getAddress() + " " + instruction);
                    }
                }
            }
            var decompiler = new DecompInterface();
            decompiler.openProgram(currentProgram);
            for (int offset : new int[]{0xe39,0x3e82,0x4d8f,0x7c23,0x845c,0x112e1,0x7451,0x2531}) {
                var function = getFunctionContaining(toAddr(offset));
                if (function == null) continue;
                var result = decompiler.decompileFunction(function, 30, monitor);
                if (result.decompileCompleted()) {
                    out.println("DECOMPILE " + function.getEntryPoint());
                    out.println(result.getDecompiledFunction().getC());
                }
            }
            decompiler.dispose();
            out.println("VISITED " + visited.size());
        } finally {
            out.close();
        }
    }
}
