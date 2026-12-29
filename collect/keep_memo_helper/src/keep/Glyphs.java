package keep;

import android.graphics.Paint;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.Base64;

/** For each line of base64 text on the input: 1 if the device's fonts draw it, else 0. */
public class Glyphs {
    public static void main(String[] arguments) throws Exception {
        // A program started bare has no fonts until it asks for the system's.
        Class.forName("android.graphics.Typeface").getMethod("loadPreinstalledSystemFontMap").invoke(null);
        Paint paint = new Paint();
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "UTF-8"));
        String line;
        StringBuilder out = new StringBuilder();
        while ((line = in.readLine()) != null) {
            line = line.trim();
            if (line.isEmpty()) {
                continue;
            }
            String text = new String(Base64.getDecoder().decode(line), "UTF-8");
            out.append(paint.hasGlyph(text) ? '1' : '0');
        }
        System.out.println(out);
        System.exit(0);
    }
}
