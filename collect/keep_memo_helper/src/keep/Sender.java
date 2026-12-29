package keep;

import android.accessibilityservice.AccessibilityServiceInfo;
import android.app.UiAutomation;
import android.app.UiAutomationConnection;
import android.os.Bundle;
import android.os.HandlerThread;
import android.os.Looper;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.Base64;

/**
 * Types and sends lines of text in the chat that is open, if and only if that chat is LINE's
 * Keep Memo (the chat with oneself). One line of base64 (UTF-8) per message on the input; one
 * line of answer each. Run on the device: CLASSPATH=keep.dex app_process / keep.Sender [title] [pause, ms]
 */
public class Sender {
    static final String LINE = "jp.naver.line.android";
    static UiAutomation automation;
    static String why = "";

    public static void main(String[] arguments) throws Exception {
        String title = arguments.length > 0 ? arguments[0] : "Keep Memo";
        long pause = arguments.length > 1 ? Long.parseLong(arguments[1]) : 350;
        connect();
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "UTF-8"));
        String line;
        int number = 0;
        while ((line = in.readLine()) != null) {
            line = line.trim();
            if (line.isEmpty()) {
                continue;
            }
            number++;
            String text = new String(Base64.getDecoder().decode(line), "UTF-8");
            String outcome = send(text, title);
            System.out.println(number + " " + outcome);
            System.out.flush();
            if (outcome.startsWith("STOP")) {
                break;
            }
            Thread.sleep(pause);
        }
        automation.disconnect();
        System.exit(0);
    }

    /** Android lets one program at a time watch the screen this way: wait for the one before. */
    static void connect() throws Exception {
        // Nothing left hanging: whatever goes wrong ends the program.
        Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
            @Override
            public void uncaughtException(Thread thread, Throwable error) {
                System.out.println("0 STOP " + error);
                System.out.flush();
                Runtime.getRuntime().halt(1);
            }
        });
        if (Looper.getMainLooper() == null) {
            Looper.prepareMainLooper();
        }
        HandlerThread thread = new HandlerThread("keep");
        thread.setDaemon(true);
        thread.start();
        Throwable last = null;
        for (int i = 0; i < 20; i++) {
            try {
                automation = new UiAutomation(thread.getLooper(), new UiAutomationConnection());
                automation.connect();
                AccessibilityServiceInfo info = automation.getServiceInfo();
                info.flags |= 0x2 | 0x10;
                automation.setServiceInfo(info);
                return;
            } catch (Throwable error) {
                last = error;
                Thread.sleep(500);
            }
        }
        System.out.println("0 STOP no way to watch the screen: " + last);
        System.out.flush();
        System.exit(1);
    }

    static AccessibilityNodeInfo find(AccessibilityNodeInfo node, String id) {
        if (node == null) {
            return null;
        }
        // Asked for by name where Android can: one question, not one for every thing on screen.
        try {
            java.util.List<AccessibilityNodeInfo> found = node.findAccessibilityNodeInfosByViewId(LINE + ":id/" + id);
            if (found != null) {
                return found.isEmpty() ? null : found.get(0);
            }
        } catch (Throwable unknown) {
            // (below, the slow way)
        }
        String name = node.getViewIdResourceName();
        if (name != null && name.endsWith(":id/" + id)) {
            return node;
        }
        for (int i = 0; i < node.getChildCount(); i++) {
            AccessibilityNodeInfo found = find(node.getChild(i), id);
            if (found != null) {
                return found;
            }
        }
        return null;
    }

    static String text(AccessibilityNodeInfo node) {
        CharSequence text = node == null ? null : node.getText();
        return text == null ? "" : text.toString();
    }

    /** The open chat, if it is Keep Memo and nothing else. */
    static AccessibilityNodeInfo keepMemo(String title) {
        AccessibilityNodeInfo root = null;
        // Right after connecting, Android has no window to tell of yet.
        for (int i = 0; i < 40 && root == null; i++) {
            root = automation.getRootInActiveWindow();
            if (root == null) {
                try {
                    Thread.sleep(100);
                } catch (InterruptedException interrupted) {
                    break;
                }
            }
        }
        if (root == null || !LINE.contentEquals(root.getPackageName())) {
            why = root == null ? "no window" : "another app in front";
            return null;
        }
        if (find(root, "chat_ui_header_keep_memo_icon") == null) {
            why = "no Keep Memo sign in the header";
            return null;
        }
        if (!text(find(root, "header_title")).trim().equals(title)) {
            why = "another title";
            return null;
        }
        return root;
    }

    static String send(String message, String title) throws Exception {
        AccessibilityNodeInfo root = keepMemo(title);
        if (root == null) {
            return "STOP the open chat is not Keep Memo (" + why + ")";
        }
        AccessibilityNodeInfo edit = find(root, "chat_ui_message_edit");
        if (edit == null) {
            return "STOP no field for the message";
        }
        Bundle bundle = new Bundle();
        bundle.putCharSequence("ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE", message);
        if (!edit.performAction(0x200000, bundle)) {
            return "FAIL the field took no text";
        }
        AccessibilityNodeInfo button = null;
        for (int i = 0; i < 20; i++) {
            Thread.sleep(60);
            root = keepMemo(title);
            if (root == null) {
                return "STOP the open chat is not Keep Memo (" + why + ")";
            }
            edit = find(root, "chat_ui_message_edit");
            button = find(root, "chat_ui_send_button_image");
            if (edit != null && text(edit).equals(message) && button != null) {
                break;
            }
            button = null;
        }
        if (button == null) {
            // Leave nothing typed behind.
            if (edit != null) {
                Bundle empty = new Bundle();
                empty.putCharSequence("ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE", "");
                edit.performAction(0x200000, empty);
            }
            return "FAIL the field does not hold the text as given";
        }
        AccessibilityNodeInfo target = button;
        boolean pressed = false;
        for (int i = 0; i < 4 && target != null && !pressed; i++) {
            pressed = target.isClickable() && target.performAction(16);
            target = target.getParent();
        }
        if (!pressed) {
            return "FAIL the send button took no press";
        }
        for (int i = 0; i < 50; i++) {
            Thread.sleep(60);
            root = automation.getRootInActiveWindow();
            edit = find(root, "chat_ui_message_edit");
            if (edit != null && !text(edit).equals(message)) {
                return "OK";
            }
        }
        return "FAIL the text stayed in the field";
    }
}
