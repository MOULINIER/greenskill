import java.util.regex.Pattern;

public class Code {
    private static final Pattern ACCESSION = Pattern.compile("NAM-[0-9]{6}");

    public static void main(String[] args) {
        for (String exhibit : args) {
            if (ACCESSION.matcher(exhibit).matches()) {
                System.out.println(exhibit);
            }
        }
    }
}
