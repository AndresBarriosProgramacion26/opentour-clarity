import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import javax.swing.text.*;
import javax.swing.text.html.*;
import javax.swing.text.html.parser.ParserDelegator;

/** Extract visible body text from an authorized local HTML snapshot. No HTTP. */
public class ExtractPage extends HTMLEditorKit.ParserCallback {
    private boolean body;
    private int hidden;
    private final StringBuilder output = new StringBuilder();

    public void handleStartTag(HTML.Tag t, MutableAttributeSet attrs, int pos) {
        if (t == HTML.Tag.BODY) body = true;
        if (t == HTML.Tag.SCRIPT || t == HTML.Tag.STYLE) hidden++;
    }
    public void handleEndTag(HTML.Tag t,int pos) {
        if (t == HTML.Tag.BODY) body = false;
        if (t == HTML.Tag.SCRIPT || t == HTML.Tag.STYLE) hidden = Math.max(0,hidden-1);
    }
    public void handleText(char[] data,int pos) {
        if (body && hidden == 0) output.append(data).append(' ');
    }
    public static void main(String[] args) throws IOException {
        if (args.length != 2) throw new IllegalArgumentException("Expected input.html output.txt");
        var page = new ExtractPage();
        try (var reader = Files.newBufferedReader(Path.of(args[0]), StandardCharsets.UTF_8)) {
            new ParserDelegator().parse(reader, page, true);
        }
        Files.writeString(Path.of(args[1]), page.output.toString().strip(), StandardOpenOption.CREATE_NEW);
    }
}
