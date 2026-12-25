import java.io.IOException;
import java.nio.file.*;
import java.util.*;

final class Drafts {
    static final Map<String,String> kinds=Map.of("Farmer","listing","Consumer","purchase",
        "Business","procurement","Personal","crop plan");
    record Item(UUID id,String crop,int kg) {
        Item {
            if(!Portal.crops.contains(crop)||kg<1||kg>1000000)throw new IllegalArgumentException();
        }
    }
    private final Path root;
    Drafts(Path root){this.root=root;}

    // Only the verified server-side session selects the account and role.
    private Path folder(Portal.Session s){
        if(!kinds.containsKey(s.role())||s.expires()<=Portal.now())throw new SecurityException();
        UUID subject=UUID.fromString(s.subject());
        if(!subject.toString().equals(s.subject()))throw new SecurityException();
        return root.resolve(subject.toString()).resolve(s.role());
    }
    synchronized List<Item> list(Portal.Session s)throws IOException{
        Path dir=folder(s);
        if(Files.notExists(dir))return List.of();
        List<Item> items=new ArrayList<>();
        try(var files=Files.newDirectoryStream(dir,"*.draft")){
            for(Path p:files){
                String[] parts=Files.readString(p).split("\\n",-1);
                if(parts.length!=2)throw new IOException("Invalid draft");
                items.add(new Item(UUID.fromString(p.getFileName().toString().replace(".draft","")),
                    parts[0],Integer.parseInt(parts[1])));
            }
        }
        items.sort(Comparator.comparing(Item::crop).thenComparing(Item::id));
        return List.copyOf(items);
    }
    synchronized boolean add(Portal.Session s,String crop,String qty)throws IOException{
        if(!qty.matches("[1-9][0-9]{0,6}"))throw new IllegalArgumentException();
        Item i=new Item(UUID.randomUUID(),crop,Integer.parseInt(qty));
        if(list(s).size()>=20)return false;
        Path dir=Files.createDirectories(folder(s));
        Path tmp=Files.createTempFile(dir,"saving-",".tmp");
        try{
            Files.writeString(tmp,i.crop()+"\n"+i.kg());
            Files.move(tmp,dir.resolve(i.id()+".draft"),StandardCopyOption.ATOMIC_MOVE);
        }finally{Files.deleteIfExists(tmp);}
        return true;
    }
    synchronized boolean remove(Portal.Session s,String id)throws IOException{
        return Files.deleteIfExists(folder(s).resolve(UUID.fromString(id)+".draft"));
    }
    String render(Portal.Session s)throws IOException{
        var items=list(s);
        String csrf="<input type=hidden name=csrf value=\""+s.csrf()+"\">";
        var html=new StringBuilder("<div class=drafts id=drafts><small>Private workspace · "+items.size()+" / 20</small><h2>Private "+kinds.get(s.role())+" drafts</h2><p>Drafts stay private. Saving one won’t publish a listing, reserve stock or charge you.</p>");
        for(Item item:items)html.append("<form class=row method=post action=/auth/remove>"+csrf+
            "<span>"+item.crop()+" · "+item.kg()+" kg</span><button name=id value=\""+item.id()+"\">Remove</button></form>");
        if(items.size()<20)html.append("<form method=post action=/auth/draft>"+csrf+
            "<label>Produce<select name=crop>"+Portal.options(Portal.crops,"Foxtail millet")+
            "</select></label><label>Quantity in kg<input required name=kg type=number min=1 max=1000000 step=1 placeholder=10 inputmode=numeric></label><button>Save private draft</button></form>");
        else html.append("<p>Remove a draft to make room for another.</p>");
        return html.append("</div>").toString();
    }
}
