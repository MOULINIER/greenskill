import java.util.ArrayList;

public class Code {
    public static void main(String[] surfSessions) {
        var exportRows = new ArrayList<String>(surfSessions.length);
        for (String session : surfSessions) {
            exportRows.add(session.strip());
        }
        exportRows.forEach(System.out::println);
    }
}
