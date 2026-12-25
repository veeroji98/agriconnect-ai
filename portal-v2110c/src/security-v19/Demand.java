import java.time.*;
import java.time.temporal.*;
import java.util.*;

final class Demand {
    static final ZoneId IST=ZoneId.of("Asia/Kolkata");
    static LocalDate monday(LocalDate date){return date.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY));}
    static LocalDate delivered(Map<?,?> order,Instant now){
        if(order.get("events") instanceof List<?> events)
            for(Object event:events)
                if(event instanceof List<?> e && e.size()>=2 && "Delivered".equals(e.get(0))){
                    try{
                        Instant at=OffsetDateTime.parse(e.get(1).toString()).toInstant();
                        if(!at.isAfter(now))return monday(at.atZone(IST).toLocalDate());
                    }catch(DateTimeException|NullPointerException ignored){}
                }
        return null;
    }
    static final class Series {
        int count,missing;
        long gross,fulfilled,cancelled,open;
        final Map<LocalDate,Long> weeks=new TreeMap<>();
        final Map<String,Long> places=new TreeMap<>();
        void add(Map<?,?> row,String place,Instant now){
            long kg=((Number)row.get("kg")).longValue();
            count++;gross+=kg;
            switch(String.valueOf(row.get("status"))){
                case "Cancelled" -> cancelled+=kg;
                case "Delivered" -> {
                    fulfilled+=kg; places.merge(place,kg,Long::sum);
                    LocalDate date=delivered(row,now);
                    if(date==null)missing++;else weeks.merge(date,kg,Long::sum);
                }
                default -> open+=kg;
            }
        }
        Map<String,Object> describe(String name,LocalDate current){
            var out=new LinkedHashMap<String,Object>();
            out.put("crop",name);out.put("orders",count);out.put("gross",gross);
            out.put("fulfilled",fulfilled);out.put("cancelled",cancelled);out.put("open",open);
            out.put("missing",missing);out.put("partial",weeks.getOrDefault(current,0L));
            out.put("origins",places.entrySet().stream().sorted(Map.Entry.<String,Long>comparingByValue().reversed())
                .map(e->Map.of("name",e.getKey(),"kg",e.getValue())).toList());
            // Discard the first observed week because coverage may start midweek.
            LocalDate start=weeks.isEmpty()?current:Collections.min(weeks.keySet()).plusWeeks(1);
            if(start.isBefore(current.minusWeeks(52)))start=current.minusWeeks(52);
            List<Long> samples=new ArrayList<>();
            List<Map<String,Object>> history=new ArrayList<>();
            for(var d=start;d.isBefore(current);d=d.plusWeeks(1)){
                long kg=weeks.getOrDefault(d,0L);samples.add(kg);
                if(!d.isBefore(current.minusWeeks(12)))history.add(Map.of("week",d.toString(),"kg",kg));
            }
            out.put("history",history);out.put("model",forecast(samples,missing));return out;
        }
    }
    static double predict(List<Long> a,int end,int window){
        double sum=0;
        for(int i=end-window;i<end;i++)sum+=a.get(i);
        return sum/window;
    }
    // Each origin excludes the target week and the preceding (in-progress) week.
    static double error(List<Long> y,int first,int window){
        double sum=0;
        for(int i=first;i<first+4;i++)sum+=Math.abs(y.get(i)-predict(y,i-1,window));
        return sum/4;
    }
    static Map<String,Object> forecast(List<Long> y,int missing){
        int n=y.size();
        long active=y.stream().filter(v->v>0).count();
        var out=new LinkedHashMap<String,Object>();
        out.put("weeks",n);out.put("active",active);
        String reason=missing>0?"Some deliveries have no usable date. Check the event history.":
            n<18||active<6?"Requires 18 complete weeks including 6 weeks with deliveries.":
            y.subList(n-4,n).stream().allMatch(v->v==0)?"No deliveries in the last four weeks.":null;
        if(reason!=null){out.put("reason",reason);return out;}
        // Eight training weeks + one gap + four selection + one gap + four evaluation targets.
        int best=1;
        for(int w:new int[]{4,8})if(error(y,n-9,w)<error(y,n-9,best))best=w;
        double mae=error(y,n-4,best),baseline=error(y,n-4,1);
        out.put("window",best);out.put("estimate",predict(y,n,best));out.put("mae",mae);out.put("baseline",baseline);
        double avg=predict(y,n,4);
        out.put("quality",mae>baseline?"Below baseline":mae>avg*0.5?"High recent error":"Limited evidence");
        return out;
    }
    static Map<String,Object> report(Map<String,Object> data,Instant now){
        var locations=new HashMap<Long,String>();
        for(Object o:(List<?>)data.get("lots")){
            var l=(Map<?,?>)o;
            if(l.get("place") instanceof String label&&!label.isBlank())locations.put(((Number)l.get("id")).longValue(),label.strip());
        }
        var groups=new TreeMap<String,Series>();
        Set<Long> seen=new HashSet<>();
        for(Object o:(List<?>)data.get("orders")){
            var r=(Map<?,?>)o;
            if(!seen.add(((Number)r.get("id")).longValue()))continue;
            String crop=Market.CROPS.get(((Number)r.get("crop")).intValue());
            String place=locations.getOrDefault(((Number)r.get("lot")).longValue(),"Unknown origin");
            groups.computeIfAbsent(crop,k->new Series()).add(r,place,now);
        }
        var current=monday(now.atZone(IST).toLocalDate());
        return Map.of("role",data.get("role"),"current",current.toString(),"target",current.plusWeeks(1).toString(),
            "rows",groups.entrySet().stream().map(e->e.getValue().describe(e.getKey(),current)).toList());
    }
}
