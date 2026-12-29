package keep;

import android.app.UiAutomation;
import android.graphics.Rect;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.File;
import java.io.FileOutputStream;

/**
 * Goes through the Keep Memo chat that is open, from where it stands back to its beginning,
 * and keeps each screen as a picture and, under the same name, what the app tells of it (in
 * the form of `uiautomator dump`). A screen is kept only while the open chat is Keep Memo, and
 * only if the app tells the same before and after the picture was taken.
 *   CLASSPATH=keep.dex app_process / keep.Capture <folder on the device> <name before the number> [title] [most screens]
 */
public class Capture {
    public static void main(String[] arguments) throws Exception {
        String folder = arguments[0];
        String name = arguments[1];
        String title = arguments.length > 2 ? arguments[2] : "Keep Memo";
        int most = arguments.length > 3 ? Integer.parseInt(arguments[3]) : 100000;
        Sender.connect();
        UiAutomation automation = Sender.automation;
        new File(folder).mkdirs();
        int kept = 0;
        int same = 0;
        String before = "";
        String outcome = "the beginning";
        while (kept < most) {
            String told = settled(title);
            if (told == null) {
                outcome = "STOP the open chat is not Keep Memo (" + Sender.why + ")";
                break;
            }
            if (told.equals(before)) {
                if (++same >= 2) {
                    break;
                }
            } else {
                same = 0;
                String path = folder + "/" + name + String.format("%04d", kept) + "n";
                Process shot = new ProcessBuilder("screencap", "-p", path + ".png").start();
                shot.waitFor();
                String after = tell(title);
                if (after == null || !after.equals(told)) {
                    new File(path + ".png").delete();
                    continue;
                }
                try (FileOutputStream file = new FileOutputStream(path + ".xml")) {
                    file.write(told.getBytes("UTF-8"));
                }
                kept++;
                before = told;
                if (kept % 20 == 0) {
                    System.out.println("screens " + kept);
                    System.out.flush();
                }
            }
            AccessibilityNodeInfo root = Sender.keepMemo(title);
            AccessibilityNodeInfo list = root == null ? null : Sender.find(root, "chathistory_message_list");
            if (list == null) {
                outcome = "STOP no list of messages";
                break;
            }
            list.performAction(0x2000);
            Thread.sleep(250);
        }
        System.out.println("kept " + kept + " ended at " + outcome);
        automation.disconnect();
        System.exit(0);
    }

    /** What the app tells, once it tells the same twice in a row. */
    static String settled(String title) throws Exception {
        String last = tell(title);
        for (int i = 0; i < 30 && last != null; i++) {
            Thread.sleep(150);
            String now = tell(title);
            if (now == null || now.equals(last)) {
                return now;
            }
            last = now;
        }
        return last;
    }

    static String tell(String title) {
        AccessibilityNodeInfo root = Sender.keepMemo(title);
        if (root == null) {
            return null;
        }
        StringBuilder out = new StringBuilder("<?xml version='1.0' encoding='UTF-8' standalone='yes' ?><hierarchy rotation=\"0\">");
        write(root, out, 0);
        return out.append("</hierarchy>").toString();
    }

    static void write(AccessibilityNodeInfo node, StringBuilder out, int index) {
        Rect box = new Rect();
        node.getBoundsInScreen(box);
        out.append("<node index=\"").append(index).append("\" text=\"");
        escape(node.getText(), out);
        out.append("\" resource-id=\"");
        escape(node.getViewIdResourceName(), out);
        out.append("\" class=\"");
        escape(node.getClassName(), out);
        out.append("\" package=\"");
        escape(node.getPackageName(), out);
        out.append("\" content-desc=\"");
        escape(node.getContentDescription(), out);
        out.append("\" bounds=\"[").append(box.left).append(',').append(box.top).append("][")
                .append(box.right).append(',').append(box.bottom).append("]\"");
        int shown = 0;
        StringBuilder inner = new StringBuilder();
        for (int i = 0; i < node.getChildCount(); i++) {
            AccessibilityNodeInfo child = node.getChild(i);
            if (child != null && child.isVisibleToUser()) {
                write(child, inner, shown++);
            }
        }
        if (shown == 0) {
            out.append(" />");
        } else {
            out.append(">").append(inner).append("</node>");
        }
    }

    static void escape(CharSequence text, StringBuilder out) {
        if (text == null) {
            return;
        }
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            switch (c) {
                case '&': out.append("&amp;"); break;
                case '<': out.append("&lt;"); break;
                case '>': out.append("&gt;"); break;
                case '"': out.append("&quot;"); break;
                case '\n': out.append("&#10;"); break;
                case '\r': out.append("&#13;"); break;
                case '\t': out.append("&#9;"); break;
                default: out.append(c);
            }
        }
    }
}
