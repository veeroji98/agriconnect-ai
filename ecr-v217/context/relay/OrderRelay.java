import java.io.*;
import java.net.URI;
import java.net.http.*;
import java.nio.channels.*;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import com.fasterxml.jackson.databind.*;
import org.apache.kafka.clients.admin.*;
import org.apache.kafka.clients.producer.*;
import org.apache.kafka.common.errors.TopicExistsException;
import org.apache.kafka.common.serialization.StringSerializer;

/** Single local publisher. Run from the project root with Java 21. */
public class OrderRelay {
    static final String BROKER = "broker:9092";
    static final String TOPIC = "agri.orders.v1";
    static final ObjectMapper JSON = new ObjectMapper();
    static final HttpClient HTTP = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(3)).build();
    static final boolean TEST = Boolean.getBoolean("agri.fixture");
    static final String KEY = TEST ? "fixture" : System.getenv("WORKER_KEY");

    static void provision() throws Exception {
        try (var admin = Admin.create(Map.of("bootstrap.servers", BROKER, "request.timeout.ms", 5000,
                "default.api.timeout.ms", 30000))) {
            for (var name : List.of(TOPIC, TOPIC+".dlq")) {
                try {
                    admin.createTopics(List.of(new NewTopic(name,3,(short)1))).all().get();
                } catch (ExecutionException ex) {
                    if (!(ex.getCause() instanceof TopicExistsException)) throw ex;
                }
                var description = admin.describeTopics(List.of(name)).allTopicNames().get().get(name);
                if (description.partitions().size()!=3) throw new IOException("Expected 3 partitions for "+name);
                System.out.println(name+" ready with 3 partitions");
            }
        }
    }

    static JsonNode api(String path) throws Exception {
        var builder = HttpRequest.newBuilder(URI.create("http://api:"+(TEST ? 18089 : 8080)+"/api/events"+path))
            .timeout(Duration.ofSeconds(8)).header("Authorization","Bearer "+KEY);
        if (!path.isEmpty()) builder.POST(HttpRequest.BodyPublishers.noBody());
        var response=HTTP.send(builder.build(),HttpResponse.BodyHandlers.ofString());
        if(response.statusCode()!=200)throw new IOException("Events API returned "+response.statusCode());
        return JSON.readTree(response.body());
    }

    static void relay(boolean once) throws Exception {
        if(KEY==null || KEY.isBlank())throw new IOException("Missing worker credential");
        var config=new Properties();
        config.put("bootstrap.servers", BROKER);
        config.put("acks","all");
        config.put("enable.idempotence","true");
        config.put("request.timeout.ms","6000");
        config.put("delivery.timeout.ms","18000");
        config.put("max.block.ms","10000");
        config.put("client.id","agri-outbox");
        try (var file=FileChannel.open(Path.of(".local/kafka-v4/publisher.lock"), StandardOpenOption.CREATE, StandardOpenOption.WRITE);
             var lock=file.tryLock();
             var producer=new KafkaProducer<String,String>(config,new StringSerializer(),new StringSerializer())) {
            if(lock==null)throw new IOException("Relay already running");
            int delay=1;
            while(!Thread.currentThread().isInterrupted()){
                try {
                    var events=api("");
                    if(!events.isArray())throw new IOException("Unexpected response from events API");
                    for(var e:events){
                        if(!e.path("id").canConvertToLong() || !e.path("trade_id").canConvertToLong())
                            throw new IOException("Missing event or order identity");
                        long id=e.get("id").longValue();
                        var envelope=JSON.createObjectNode().put("version",1);
                        envelope.set("data",e);
                        var record=new ProducerRecord<>(TOPIC,e.get("trade_id").asText(),JSON.writeValueAsString(envelope));
                        // An ambiguous send or HTTP failure leaves the event eligible for a replay.
                        var result=producer.send(record).get();
                        api("/"+id+"/ack");
                        System.out.printf("Published event=%d partition=%d offset=%d%n",id,result.partition(),result.offset());
                    }
                    delay=1;
                    if(once)return;
                    if(events.size()<100)Thread.sleep(1500);
                } catch(InterruptedException ex){throw ex;}
                  catch(Exception ex){
                    if(once)throw ex;
                    System.err.printf("Relay waiting %ds after %s. Check Spring Boot, worker key and Kafka.%n",
                        delay,ex.getClass().getSimpleName());
                    Thread.sleep(delay*1000L);
                    delay=Math.min(30,delay*2);
                }
            }
        }
    }
    public static void main(String[] args) throws Exception {
        if(args.length>0 && args[0].equals("init")){provision();return;}
        relay(args.length>0 && args[0].equals("once"));
    }
}
