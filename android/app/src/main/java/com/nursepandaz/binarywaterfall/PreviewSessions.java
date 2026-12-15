/* GPL-3.0-or-later; see the repository LICENSE. */
package com.nursepandaz.binarywaterfall;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.util.regex.Pattern;

final class PreviewSessions {
    private static final Pattern SESSION_NAME = Pattern.compile("session--?[0-9]+");
    private boolean started;

    // All preview activities share one process and one instance of this class.
    synchronized void clearLeftoversOnce(File cacheDir) {
        if (started) return;
        started = true;
        File[] sessions = cacheDir.listFiles(file -> SESSION_NAME.matcher(file.getName()).matches());
        if (sessions == null) return;
        for (File session : sessions) {
            remove(session);
        }
    }

    static void remove(File session) {
        if (!Files.isDirectory(session.toPath(), LinkOption.NOFOLLOW_LINKS)) return;
        new File(session, "input.bin").delete();
        new File(session, "audio.wav").delete();
        session.delete();
    }
}
