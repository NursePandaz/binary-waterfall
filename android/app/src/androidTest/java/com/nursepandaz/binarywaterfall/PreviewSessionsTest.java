package com.nursepandaz.binarywaterfall;

import java.io.File;
import java.nio.file.Files;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;
import static org.junit.Assert.*;

public final class PreviewSessionsTest {
    @Rule public final TemporaryFolder temporary = new TemporaryFolder();

    @Test public void relaunchCleansAbandonedCopiesButRecreationKeepsLiveOnes() throws Exception {
        File cache = temporary.newFolder("cache");
        PreviewSessions process = new PreviewSessions();
        process.clearLeftoversOnce(cache);

        File live = new File(cache, "session-314");
        assertTrue(live.mkdir());
        File input = new File(live, "input.bin");
        File audio = new File(live, "audio.wav");
        assertTrue(input.createNewFile());
        assertTrue(audio.createNewFile());
        process.clearLeftoversOnce(cache);
        assertTrue(input.isFile());
        assertTrue(audio.isFile());

        new PreviewSessions().clearLeftoversOnce(cache);
        assertFalse(live.exists());
    }

    @Test public void sweepLeavesUnrelatedCacheAndLinkedDirectoriesAlone() throws Exception {
        File cache = temporary.newFolder("cache");
        File unrelated = new File(cache, "session-not-a-timestamp");
        assertTrue(unrelated.mkdir());
        File original = new File(unrelated, "input.bin");
        assertTrue(original.createNewFile());
        File link = new File(cache, "session-42");
        Files.createSymbolicLink(link.toPath(), unrelated.toPath());

        File partial = new File(cache, "session--12");
        assertTrue(partial.mkdir());
        File copy = new File(partial, "input.bin");
        File extra = new File(partial, "other");
        assertTrue(copy.createNewFile());
        assertTrue(extra.createNewFile());
        new PreviewSessions().clearLeftoversOnce(cache);
        assertFalse(copy.exists());
        assertTrue(extra.isFile());
        assertTrue(original.isFile());
        assertTrue(Files.isSymbolicLink(link.toPath()));
    }
}
