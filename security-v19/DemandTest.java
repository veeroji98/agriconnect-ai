import java.time.*;
import java.util.*;
public class DemandTest {
    static void check(boolean value){if(!value)throw new AssertionError();}
    static Map<String,Object> order(int id,String state,String when){
        return Map.of("id",id,"lot",9,"crop",2,"kg",10,"status",state,"events",List.of(List.of(state,when)));
    }
    public static void main(String[] args){
        Instant now=Instant.parse("2026-12-22T07:00:00Z");
        var r=order(1,"Delivered","2026-12-20T19:00:00Z");
        check(Demand.delivered(r,now).equals(LocalDate.parse("2026-12-21")));
        check(Demand.delivered(order(2,"Delivered","2026-12-27T09:00:00Z"),now)==null);
        var snapshot=Map.<String,Object>of("role","Farmer","lots",List.of(Map.of("id",9,"place","Guntur")),
            "orders",List.of(r,r,order(2,"Cancelled",""),order(3,"Reserved","")));
        var row=(Map<?,?>)((List<?>)Demand.report(snapshot,now).get("rows")).getFirst();
        check(row.get("gross").equals(30L)&&row.get("fulfilled").equals(10L)&&row.get("partial").equals(10L));
        check(row.get("cancelled").equals(10L)&&row.get("open").equals(10L));
        var y=new ArrayList<>(Collections.nCopies(17,20L));
        check(Demand.forecast(y,0).containsKey("reason"));y.add(20L);
        check(Demand.forecast(y,1).containsKey("reason"));
        check(Demand.forecast(y,0).get("mae").equals(0.0));
        y.set(17,80L);
        check(Demand.forecast(y,0).get("mae").equals(15.0));
        check(Demand.forecast(y,0).get("window").equals(1));
        check(Demand.forecast(Collections.nCopies(20,0L),0).containsKey("reason"));
        var wave=new ArrayList<Long>();for(int i=0;i<24;i++)wave.add(i%2==0?10L:30L);
        check(Demand.forecast(wave,0).get("estimate").equals(30.0));
        check(Demand.forecast(wave,0).get("mae").equals(0.0));
        System.out.println("PASS V19 account totals, duplicate orders, IST cutoffs, minimum history and holdout errors");
    }
}
