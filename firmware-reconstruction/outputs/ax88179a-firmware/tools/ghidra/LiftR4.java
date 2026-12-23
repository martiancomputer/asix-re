import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.program.model.address.*;
import ghidra.program.model.symbol.SourceType;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import java.io.*;
import java.util.*;
import java.nio.file.*;
public class LiftR4 extends GhidraScript {
    public void run() throws Exception {
        var dir=Paths.get(getScriptArgs()[0]);
        var listing=currentProgram.getListing();
        var fm=currentProgram.getFunctionManager();
        var targets=new TreeSet<Integer>();
        for (String s:Files.readAllLines(dir.resolve("entries.csv"))) {
            if(!s.startsWith("entry"))targets.add(Integer.parseInt(s.split(",")[0],16));
        }
        var bodies=Files.readAllLines(dir.resolve("bodies.tsv"));
        var blocks=new AddressSet();
        for (String s:bodies) {
            String[] fields=s.split("\t");
            int p=Integer.parseInt(fields[0],16);
            if(p==0)continue;
            for(String range:fields[1].split(",")){
                String[] ends=range.split("-");
                blocks.addRange(toAddr(Integer.parseInt(ends[0],16)),toAddr(Integer.parseInt(ends[1],16)));
            }
        }
        // All changes below apply only to an ephemeral read-only project transaction.
        fm.getFunctions(true).forEachRemaining(f->targets.add((int)f.getEntryPoint().getOffset()));
        for (int t:targets)fm.removeFunction(toAddr(t));
        listing.clearCodeUnits(toAddr(0),toAddr(78954),false);
        for (String s:bodies) {
            int p=Integer.parseInt(s.split("\t")[0],16);
            if(p==0) continue;
            if(getInstructionAt(toAddr(p))==null)new DisassembleCommand(toAddr(p),blocks,true).applyTo(currentProgram,monitor);
        }
        int missing=0;
        for(String line:Files.readAllLines(dir.resolve("instructions.csv"))){
            if(line.startsWith("pc,")||line.startsWith("00000,"))continue;
            var a=toAddr(Integer.parseInt(line.substring(0,5),16));
            if(getInstructionAt(a)==null)new DisassembleCommand(a,blocks,false).applyTo(currentProgram,monitor);
            if(getInstructionAt(a)==null)missing++;
        }
        println("Missing instruction starts: "+missing);
        var dc=new DecompInterface();
        var jobs=new ArrayList<ghidra.program.model.listing.Function>();
        try(var report=new PrintWriter(dir.resolve("lift.tsv").toFile())){
            for (String s:bodies) {
                String[] fields=s.split("\t");int p=Integer.parseInt(fields[0],16);
                if(p==0)continue;
                var body=new AddressSet();
                for(String range:fields[1].split(",")){
                    String[] ends=range.split("-");
                    body.addRange(toAddr(Integer.parseInt(ends[0],16)),toAddr(Integer.parseInt(ends[1],16)));
                }
                if(getInstructionAt(toAddr(p))==null){report.println(fields[0]+"\tno instruction");continue;}
                try{jobs.add(fm.createFunction(fields[2],toAddr(p),body,SourceType.USER_DEFINED));}
                catch(Exception ex){report.println(fields[0]+"\t"+ex.getClass().getSimpleName());}
            }
            dc.openProgram(currentProgram);
            try(var out=new PrintWriter(dir.resolve("pseudocode.c.txt").toFile())){
                out.println("/* Ghidra hypotheses. Signatures, register arguments and indirect dispatch require validation. */");
                for(var f:jobs){
                    monitor.checkCancelled();
                    var res=dc.decompileFunction(f,15,monitor);
                    if(res.decompileCompleted() && res.getDecompiledFunction()!=null){
                        out.println("\n/* "+f.getEntryPoint()+" */");
                        out.println(res.getDecompiledFunction().getC());
                        report.println(f.getEntryPoint()+"\tok");
                    }else {report.println(f.getEntryPoint()+"\tunresolved");println(f.getEntryPoint()+" "+res.getErrorMessage());}
                }
            }
        }finally{dc.dispose();}
    }
}
