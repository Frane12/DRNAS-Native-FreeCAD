package org.drnas.freecad.bootstrap;

import java.io.*;
import java.nio.file.*;
import java.util.Arrays;
import java.util.zip.*;

/** Characterization of shipped v0.3.6 and v0.3.8 behavior, NOT a desired acceptance test. */
public final class FcstdOverwriteInterruptionCharacterization {
    private static void require(boolean b, String reason) {
        if (!b) throw new AssertionError(reason);
    }
    private static void fixture(File file, String text) throws IOException {
        try (ZipOutputStream zip = new ZipOutputStream(new FileOutputStream(file))) {
            zip.putNextEntry(new ZipEntry("Document.xml"));
            zip.write(text.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            zip.closeEntry();
        }
    }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("fcstd-overwrite-interruption-");
        File oldExternal = dir.resolve("existing.FCStd").toFile();
        File newPrivate = dir.resolve("snapshot.FCStd").toFile();
        fixture(oldExternal, "<Document><Version>old</Version></Document>");
        fixture(newPrivate, "<Document><Version>new</Version></Document>");
        byte[] oldBytes = Files.readAllBytes(oldExternal.toPath());
        byte[] newBytes = Files.readAllBytes(newPrivate.toPath());
        require(!Arrays.equals(oldBytes,newBytes), "distinct fixtures");
        boolean failed = false;
        try {
            FcstdTransfer.writeAndVerify(newPrivate, () -> {
                FileOutputStream live = new FileOutputStream(oldExternal, false);
                return new OutputStream() {
                    @Override public void write(int b) throws IOException {
                        live.write(b);
                        throw new IOException("injected partial write");
                    }
                    @Override public void write(byte[] b, int off, int len) throws IOException {
                        live.write(b, off, Math.min(7,len));
                        throw new IOException("injected partial write");
                    }
                    @Override public void close() throws IOException { live.close(); }
                };
            }, () -> new FileInputStream(oldExternal));
        } catch (IOException expected) {
            require(expected.getMessage().contains("injected partial write"), "actual injected failure");
            failed = true;
        }
        byte[] oldAfter = Files.readAllBytes(oldExternal.toPath());
        require(failed, "transfer must report failure");
        require(!Arrays.equals(oldBytes,oldAfter), "characterization: old destination overwritten");
        require(oldAfter.length == 7, "characterization: provider retained 7-byte prefix");
        require(Arrays.equals(newBytes, Files.readAllBytes(newPrivate.toPath())), "new private snapshot retained");
        boolean invalid = false;
        try (ZipFile zip = new ZipFile(oldExternal)) { } catch (ZipException expected) { invalid = true; }
        require(invalid, "old external ZIP no longer opens");
        try (ZipFile zip = new ZipFile(newPrivate)) {
            require(zip.getEntry("Document.xml") != null, "new private ZIP opens");
        }
        System.out.printf("REPRODUCED: old external=%d bytes -> %d bytes; transfer failed; new private=%d bytes unchanged and ZIP-readable.%n", oldBytes.length, oldAfter.length, newBytes.length);
    }
}
