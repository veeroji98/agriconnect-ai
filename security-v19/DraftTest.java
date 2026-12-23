import java.util.*;
import java.nio.file.*;
public class DraftTest {
    static void check(boolean pass){if(!pass)throw new AssertionError();}
    static Portal.Session user(String role){
        return new Portal.Session(role,Portal.now()+180,UUID.randomUUID().toString(),Portal.random());
    }
    public static void main(String[] args)throws Exception{
        Path root=Files.createTempDirectory("agri-drafts-");
        try{
            Drafts store=new Drafts(root);
            for(String role:Drafts.kinds.keySet()){
                var a=user(role);
                var b=user(role);
                check(store.add(a,"Maize","17"));
                var item=new Drafts(root).list(a).getFirst();
                check(item.kg()==17 && item.crop().equals("Maize"));
                check(store.list(b).isEmpty() && !store.render(b).contains("17 kg"));
                check(!store.remove(b,item.id().toString()));
                check(store.render(a).contains("Maize · 17 kg"));
                check(store.remove(a,item.id().toString()) && store.list(a).isEmpty());
                System.out.println("PASS "+role+" isolation, persistence and removal");
            }
            var a=user("Farmer");
            for(String q:List.of("0","-1","1.2","1000001")){
                try{store.add(a,"Rice",q);throw new AssertionError();}
                catch(IllegalArgumentException expected){}
            }
            try{store.list(new Portal.Session("Farmer",0,a.subject(),"x"));throw new AssertionError();}
            catch(SecurityException expected){}
            for(int n=0;n<20;n++)check(store.add(a,"Rice","1"));
            check(!store.add(a,"Rice","10")&&store.list(a).size()==20);
            System.out.println("PASS quantity bounds, session expiry and per-account limit");
        }finally{
            try(var paths=Files.walk(root)){
                for(Path p:paths.sorted(Comparator.reverseOrder()).toList())Files.delete(p);
            }
        }
    }
}
