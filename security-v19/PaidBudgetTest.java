import java.util.concurrent.atomic.*;
import java.util.stream.IntStream;
class PaidBudgetTest {
    static void check(boolean ok){if(!ok)throw new AssertionError();}
    public static void main(String[] args){
        var time=new AtomicLong();
        var b=new PaidBudget(time::get);
        check(b.admit(null)==403&&b.admit(" ")==403);
        check(b.admit("a")==200);
        time.set(1);
        check(b.admit("a")==200&&b.admit("a")==200&&b.admit("a")==429);
        check(b.admit("b")==200&&b.admit("c")==200&&b.admit("d")==429);
        time.set(59_999_999_999L);
        check(b.admit("a")==429);
        time.incrementAndGet();
        check(b.admit("a")==200&&b.admit("d")==429);
        for(int i=6;i<25;i++){time.addAndGet(60_000_000_000L);check(b.admit("a")==200);}
        time.addAndGet(60_000_000_000L);
        check(b.admit("b")==503);
        var concurrent=new PaidBudget(()->0);
        check(IntStream.range(0,100).parallel().filter(i->concurrent.admit(""+i)==200).count()==5);
        System.out.println("PASS V19 subject, rolling window, launch cap and concurrent admissions");
    }
}
