import java.util.ArrayDeque;
import java.util.function.LongSupplier;

/** Per JVM, monotonic rolling minute. Retain at most five subject references. */
final class PaidBudget {
    private record Attempt(String user,long time){}
    private final ArrayDeque<Attempt> recent=new ArrayDeque<>();
    private final LongSupplier clock;
    private int used;
    PaidBudget(){this(System::nanoTime);}
    PaidBudget(LongSupplier clock){this.clock=clock;}
    synchronized int admit(String subject){
        if(subject==null||subject.isBlank())return 403;
        if(used>=25)return 503;
        long now=clock.getAsLong();
        while(!recent.isEmpty()&&now-recent.peek().time()>=60_000_000_000L)recent.remove();
        if(recent.size()>=5||recent.stream().filter(a->a.user().equals(subject)).count()>=3)return 429;
        recent.add(new Attempt(subject,now));
        used++;
        return 200;
    }
}
