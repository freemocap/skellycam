//! Link the pinned OpenPnP and TurboJPEG static libraries for this target.
use sha2::{Digest, Sha256};
use std::env;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::Command;

const RELEASE: &str = "build.23";
const DOWNLOAD_ROOT: &str = "https://github.com/jonmatthis/openpnp-capture/releases/download";

fn artifact(target: &str) -> (&'static str, &'static str) {
    match target {
        "x86_64-pc-windows-msvc" => (
            "openpnp-capture-windows-x86_64.zip",
            "a356a1687c9f412e976385dd7dc3935ff962fcb2075b5a433215968af235b964",
        ),
        "aarch64-pc-windows-msvc" => (
            "openpnp-capture-windows-arm64.zip",
            "f36283540bb8c4da9bffab2df0bada255454be9996f7068e2776043d9a10647d",
        ),
        "x86_64-apple-darwin" => (
            "openpnp-capture-macos-x86_64.tar.gz",
            "68a00c0f6bc13fd30623d1be4442da95cbc22881e20ebb75e24e8f71bd7fa020",
        ),
        "aarch64-apple-darwin" => (
            "openpnp-capture-macos-arm64.tar.gz",
            "4c9408abd16217acff58c3af14308ee38b9f96d6c4281690684d5c406761fefb",
        ),
        "x86_64-unknown-linux-gnu" => (
            "openpnp-capture-linux-x86_64.tar.gz",
            "3cc15ea5474e7967bb17dc7bb9e8f41066132513119561433b955803e8da7b8b",
        ),
        "aarch64-unknown-linux-gnu" => (
            "openpnp-capture-linux-arm64.tar.gz",
            "b161312f50486630f092bacb0148bdd7ad82de6fc4abc7ceaf7d1538ba57e0a9",
        ),
        _ => panic!("No OpenPnP static library for {target}"),
    }
}

fn cached_archive(cache: &Path, name: &str, sha256: &str) -> PathBuf {
    let archive = cache.join(name);
    if let Ok(bytes) = fs::read(&archive) {
        if format!("{:x}", Sha256::digest(&bytes)) == sha256 {
            return archive;
        }
    }
    assert!(
        env::var_os("SKIP_OPENPNP_DOWNLOAD").is_none(),
        "A verified {RELEASE} archive is required at {} for offline builds",
        archive.display()
    );
    let url = format!("{DOWNLOAD_ROOT}/{RELEASE}/{name}");
    let mut response = ureq::get(&url)
        .call()
        .unwrap_or_else(|e| panic!("Downloading {url}: {e}"));
    let bytes = response
        .body_mut()
        .read_to_vec()
        .expect("Read OpenPnP archive");
    assert_eq!(
        format!("{:x}", Sha256::digest(&bytes)),
        sha256,
        "Invalid digest for {url}"
    );
    fs::create_dir_all(cache).expect("Create OpenPnP archive cache");
    let mut file =
        tempfile::NamedTempFile::new_in(cache).expect("Create temporary OpenPnP archive");
    file.write_all(&bytes).expect("Write OpenPnP archive");
    file.persist(&archive)
        .expect("Publish verified OpenPnP archive");
    archive
}

fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-env-changed=SKIP_OPENPNP_DOWNLOAD");
    let target = env::var("TARGET").expect("Cargo build target");
    let out = PathBuf::from(env::var_os("OUT_DIR").expect("Cargo output directory"));
    let profile = out.ancestors().nth(3).expect("Cargo profile directory");
    let (name, sha256) = artifact(&target);
    let archive = cached_archive(&profile.join("build-artifacts").join(RELEASE), name, sha256);

    // Extract in this build's output directory. A cached directory by itself does
    // not establish that a previous extraction completed or belongs to this target.
    let status = Command::new("tar")
        .arg("-xf")
        .arg(&archive)
        .arg("-C")
        .arg(&out)
        .status()
        .expect("Start tar to extract OpenPnP libraries");
    assert!(status.success(), "Could not extract {}", archive.display());
    let windows = target.contains("windows");
    let libraries = if windows {
        ["openpnp-capture", "turbojpeg-static"]
    } else {
        ["openpnp-capture", "turbojpeg"]
    };
    let lib_dir = out.join("lib");
    println!("cargo:rustc-link-search=native={}", lib_dir.display());
    for lib in libraries {
        let filename = if windows {
            format!("{lib}.lib")
        } else {
            format!("lib{lib}.a")
        };
        let path = lib_dir.join(filename);
        assert!(path.is_file(), "{name} did not provide {}", path.display());
        println!("cargo:rustc-link-lib=static={lib}");
    }
    if windows {
        for lib in ["ole32", "oleaut32", "strmiids"] {
            println!("cargo:rustc-link-lib={lib}");
        }
    } else if target.contains("darwin") {
        println!("cargo:rustc-link-lib=c++");
        for framework in [
            "AVFoundation",
            "Foundation",
            "CoreMedia",
            "CoreVideo",
            "Accelerate",
            "IOKit",
        ] {
            println!("cargo:rustc-link-lib=framework={framework}");
        }
    } else {
        println!("cargo:rustc-link-lib=stdc++");
    }
}
