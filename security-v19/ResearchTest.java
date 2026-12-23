public class ResearchTest {
    public static void main(String[] args)throws Exception{
        Research r=new Research();
        if(r.enabled()||r.run("",false).status()!=400||r.run("x",true).status()!=409)throw new AssertionError();
        var result=r.run("How do buyer limits affect split shipments?",false);
        if(result.status()!=200||!result.body().contains("Split shipment"))throw new AssertionError(result);
        System.out.println("PASS Java 21 process bridge, local retrieval and keyless safeguards");
    }
}
