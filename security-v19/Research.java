import java.io.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Small lab adapter. No session credentials or database access pass into the retrieval process. */
final class Research {
    record Reply(int status,String body){}
    private final String key;
    private final Semaphore slots=new Semaphore(2);
    private final AtomicInteger requests=new AtomicInteger();
    private final PaidBudget budget=new PaidBudget();
    Research()throws IOException{
        key=Boolean.getBoolean("agri.generate")?new BufferedReader(new InputStreamReader(System.in,UTF_8)).readLine():"";
    }
    boolean enabled(){return key!=null&&!key.isBlank();}
    Reply run(String raw,boolean generate){return run(raw,generate,false,null);}
    Reply run(String raw,boolean generate,boolean hybrid,String subject){
        if(hybrid&&!generate)return new Reply(400,"{}");
        String q=raw.strip();
        if(q.isEmpty()||q.length()>360||q.chars().anyMatch(Character::isISOControl))return new Reply(400,"{}");
        if(generate&&!enabled())return new Reply(409,"{}");
        if(!slots.tryAcquire())return new Reply(429,"{}");
        long start=System.nanoTime();
        int id=requests.incrementAndGet();
        Process child=null;
        int status=503;
        try{
            if(generate){
                int decision=budget.admit(subject);
                if(decision!=200){status=decision;return new Reply(status,"{}");}
            }
            var pb=new ProcessBuilder("python3","-I","-B","security-v19/research.py");
            if(hybrid)pb.command().add("--hybrid");
            pb.environment().keySet().retainAll(java.util.Set.of("PATH","LANG","LC_ALL","SSL_CERT_FILE","SSL_CERT_DIR"));
            pb.redirectError(ProcessBuilder.Redirect.DISCARD);
            child=pb.start();
            try(var stream=child.getOutputStream()){
                stream.write(((generate?key:"")+"\n"+q).getBytes(UTF_8));
            }
            var reader=child.getInputStream();
            var output=new FutureTask<byte[]>(()->reader.readNBytes(16385));
            Thread.startVirtualThread(output);
            if(!child.waitFor(hybrid?46:generate?35:8,TimeUnit.SECONDS))return new Reply(status,"{}");
            byte[] bytes=output.get(2,TimeUnit.SECONDS);
            if(child.exitValue()!=0||bytes.length==0||bytes.length>16384)return new Reply(status,"{}");
            String result=new String(bytes,UTF_8).strip();
            if(!result.startsWith("{")||!result.endsWith("}"))return new Reply(status,"{}");
            status=200;return new Reply(status,result);
        }catch(InterruptedException e){Thread.currentThread().interrupt();return new Reply(status,"{}");}
        catch(Exception e){return new Reply(status,"{}");}
        finally{
            if(child!=null&&child.isAlive())child.destroyForcibly();
            slots.release();
            System.out.printf("AGRI_RAG request=%d generation_requested=%b status=%d elapsed_ms=%d%n",
                id,generate,status,(System.nanoTime()-start)/1_000_000);
        }
    }
}
