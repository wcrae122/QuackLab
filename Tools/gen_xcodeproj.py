#!/usr/bin/env python3
"""Generate QuackLab.xcodeproj (project.pbxproj + shared scheme + workspace).

This is a tiny, dependency-free stand-in for `xcodegen generate --spec project.yml`
so the project can be regenerated on machines without XcodeGen installed.

Usage: python3 Tools/gen_xcodeproj.py
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT_NAME = "QuackLab"
APP_TARGET = "QuackLab"
TEST_TARGET = "QuackLabTests"
BUNDLE_PREFIX = "com.wcrae"
DEPLOYMENT_TARGET = "18.0"
SWIFT_VERSION = "5.0"

GROUP_ORDER = ["Models", "Views", "Support", "Resources"]


def uid(key: str) -> str:
    return hashlib.md5(key.encode("utf-8")).hexdigest()[:24].upper()


def q(value: str) -> str:
    """Quote a pbxproj value when needed."""
    if value == "":
        return '""'
    safe = all(c.isalnum() or c in "._/" for c in value)
    if safe and not value.startswith("$"):
        return value
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def collect_app_files() -> dict[str, list[Path]]:
    app_dir = ROOT / APP_TARGET
    groups: dict[str, list[Path]] = {}
    for sub in GROUP_ORDER:
        folder = app_dir / sub
        files = []
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                if path.is_file() and path.suffix in {".swift", ".wav", ".mp3", ".m4a", ".mp4"}:
                    files.append(path)
                elif path.is_dir() and path.suffix == ".xcassets":
                    files.append(path)
        groups[sub] = files
    top_swift = sorted(p for p in app_dir.glob("*.swift") if p.is_file())
    groups["__root__"] = top_swift
    return groups


def file_type(path: Path) -> str:
    suffix = path.suffix
    return {
        ".swift": "sourcecode.swift",
        ".wav": "audio.wav",
        ".mp3": "audio.mp3",
        ".m4a": "audio.m4a",
        ".mp4": "video.mp4",
        ".xcassets": "folder.assetcatalog",
    }[suffix]


def relative_name(path: Path) -> str:
    if path.suffix == ".xcassets":
        return path.name
    return path.name


def build_pbxproj() -> str:
    groups = collect_app_files()
    test_files = sorted((ROOT / TEST_TARGET).glob("*.swift"))

    lines: list[str] = []
    add = lines.append

    build_files: list[str] = []
    file_refs: list[str] = []
    source_phase_app: list[str] = []
    source_phase_tests: list[str] = []
    resource_phase_app: list[str] = []

    def add_file(path: Path, group_key: str, target: str) -> str:
        rel = path.relative_to(ROOT).as_posix()
        ref_id = uid(f"ref:{rel}")
        build_id = uid(f"build:{target}:{rel}")
        name = path.name
        ft = file_type(path)
        file_refs.append(
            f"\t\t{ref_id} /* {name} */ = {{isa = PBXFileReference; lastKnownFileType = {ft}; path = {q(name)}; sourceTree = \"<group>\"; }};"
        )
        build_files.append(
            f"\t\t{build_id} /* {name} in {'Resources' if ft.startswith('audio') or ft.startswith('video') or ft == 'folder.assetcatalog' else 'Sources'} */ = {{isa = PBXBuildFile; fileRef = {ref_id} /* {name} */; }};"
        )
        if ft.startswith("audio") or ft.startswith("video") or ft == "folder.assetcatalog":
            resource_phase_app.append(f"\t\t\t\t{build_id} /* {name} in Resources */,")
        elif target == APP_TARGET:
            source_phase_app.append(f"\t\t\t\t{build_id} /* {name} in Sources */,")
        else:
            source_phase_tests.append(f"\t\t\t\t{build_id} /* {name} in Sources */,")
        return ref_id

    # App files
    group_children: dict[str, list[str]] = {}
    for key in GROUP_ORDER + ["__root__"]:
        children = []
        for path in groups.get(key, []):
            ref_id = add_file(path, key, APP_TARGET)
            children.append(f"\t\t\t\t{ref_id} /* {path.name} */,")
        group_children[key] = children

    test_children = []
    for path in test_files:
        ref_id = add_file(path, TEST_TARGET, TEST_TARGET)
        test_children.append(f"\t\t\t\t{ref_id} /* {path.name} */,")

    app_product_id = uid("product:app")
    test_product_id = uid("product:tests")

    # Groups
    group_entries: list[str] = []
    subgroup_ids: dict[str, str] = {}
    for key in GROUP_ORDER:
        gid = uid(f"group:{key}")
        subgroup_ids[key] = gid
        group_entries.append(
            "\n".join(
                [
                    f"\t\t{gid} /* {key} */ = {{",
                    "\t\t\tisa = PBXGroup;",
                    "\t\t\tchildren = (",
                    *group_children[key],
                    "\t\t\t);",
                    f"\t\t\tpath = {key};",
                    "\t\t\tsourceTree = \"<group>\";",
                    "\t\t};",
                ]
            )
        )

    app_group_id = uid("group:app")
    app_children = [f"\t\t\t\t{subgroup_ids[key]} /* {key} */," for key in GROUP_ORDER] + group_children["__root__"]
    group_entries.append(
        "\n".join(
            [
                f"\t\t{app_group_id} /* {APP_TARGET} */ = {{",
                "\t\t\tisa = PBXGroup;",
                "\t\t\tchildren = (",
                *app_children,
                "\t\t\t);",
                f"\t\t\tpath = {APP_TARGET};",
                "\t\t\tsourceTree = \"<group>\";",
                "\t\t};",
            ]
        )
    )

    tests_group_id = uid("group:tests")
    group_entries.append(
        "\n".join(
            [
                f"\t\t{tests_group_id} /* {TEST_TARGET} */ = {{",
                "\t\t\tisa = PBXGroup;",
                "\t\t\tchildren = (",
                *test_children,
                "\t\t\t);",
                f"\t\t\tpath = {TEST_TARGET};",
                "\t\t\tsourceTree = \"<group>\";",
                "\t\t};",
            ]
        )
    )

    products_group_id = uid("group:products")
    group_entries.append(
        "\n".join(
            [
                f"\t\t{products_group_id} /* Products */ = {{",
                "\t\t\tisa = PBXGroup;",
                "\t\t\tchildren = (",
                f"\t\t\t\t{app_product_id} /* {APP_TARGET}.app */,",
                f"\t\t\t\t{test_product_id} /* {TEST_TARGET}.xctest */,",
                "\t\t\t);",
                "\t\t\tname = Products;",
                "\t\t\tsourceTree = \"<group>\";",
                "\t\t};",
            ]
        )
    )

    main_group_id = uid("group:main")
    group_entries.append(
        "\n".join(
            [
                f"\t\t{main_group_id} = {{",
                "\t\t\tisa = PBXGroup;",
                "\t\t\tchildren = (",
                f"\t\t\t\t{app_group_id} /* {APP_TARGET} */,",
                f"\t\t\t\t{tests_group_id} /* {TEST_TARGET} */,",
                f"\t\t\t\t{products_group_id} /* Products */,",
                "\t\t\t);",
                "\t\t\tsourceTree = \"<group>\";",
                "\t\t};",
            ]
        )
    )

    # IDs
    project_id = uid("project")
    app_target_id = uid("target:app")
    test_target_id = uid("target:tests")
    app_sources_phase = uid("phase:app:sources")
    app_resources_phase = uid("phase:app:resources")
    test_sources_phase = uid("phase:tests:sources")
    proxy_id = uid("proxy:tests")
    dependency_id = uid("dependency:tests")

    proj_cfg_list_id = uid("cfglist:project")
    app_cfg_list_id = uid("cfglist:app")
    test_cfg_list_id = uid("cfglist:tests")
    proj_debug_id = uid("cfg:project:debug")
    proj_release_id = uid("cfg:project:release")
    app_debug_id = uid("cfg:app:debug")
    app_release_id = uid("cfg:app:release")
    test_debug_id = uid("cfg:tests:debug")
    test_release_id = uid("cfg:tests:release")

    shared_project_settings = """\t\t\t\tALWAYS_SEARCH_USER_PATHS = NO;
\t\t\t\tCLANG_ANALYZER_NONNULL = YES;
\t\t\t\tCLANG_ANALYZER_NUMBER_OBJECT_CONVERSION = YES_AGGRESSIVE;
\t\t\t\tCLANG_CXX_LANGUAGE_STANDARD = "gnu++14";
\t\t\t\tCLANG_CXX_LIBRARY = "libc++";
\t\t\t\tCLANG_ENABLE_MODULES = YES;
\t\t\t\tCLANG_ENABLE_OBJC_ARC = YES;
\t\t\t\tCLANG_ENABLE_OBJC_WEAK = YES;
\t\t\t\tCLANG_WARN_BLOCK_CAPTURE_AUTORELEASING = YES;
\t\t\t\tCLANG_WARN_BOOL_CONVERSION = YES;
\t\t\t\tCLANG_WARN_COMMA = YES;
\t\t\t\tCLANG_WARN_CONSTANT_CONVERSION = YES;
\t\t\t\tCLANG_WARN_DEPRECATED_OBJC_IMPLEMENTATIONS = YES;
\t\t\t\tCLANG_WARN_DIRECT_OBJC_ISA_USAGE = YES_ERROR;
\t\t\t\tCLANG_WARN_DOCUMENTATION_COMMENTS = YES;
\t\t\t\tCLANG_WARN_EMPTY_BODY = YES;
\t\t\t\tCLANG_WARN_ENUM_CONVERSION = YES;
\t\t\t\tCLANG_WARN_INFINITE_RECURSION = YES;
\t\t\t\tCLANG_WARN_INT_CONVERSION = YES;
\t\t\t\tCLANG_WARN_NON_LITERAL_NULL_CONVERSION = YES;
\t\t\t\tCLANG_WARN_OBJC_IMPLICIT_RETAIN_SELF = YES;
\t\t\t\tCLANG_WARN_OBJC_LITERAL_CONVERSION = YES;
\t\t\t\tCLANG_WARN_OBJC_ROOT_CLASS = YES_ERROR;
\t\t\t\tCLANG_WARN_QUOTED_INCLUDE_IN_FRAMEWORK_HEADER = YES;
\t\t\t\tCLANG_WARN_RANGE_LOOP_ANALYSIS = YES;
\t\t\t\tCLANG_WARN_STRICT_PROTOTYPES = YES;
\t\t\t\tCLANG_WARN_SUSPICIOUS_MOVE = YES;
\t\t\t\tCLANG_WARN_UNGUARDED_AVAILABILITY = YES_AGGRESSIVE;
\t\t\t\tCLANG_WARN_UNREACHABLE_CODE = YES;
\t\t\t\tCLANG_WARN__DUPLICATE_METHOD_MATCH = YES;
\t\t\t\tCODE_SIGN_STYLE = Automatic;
\t\t\t\tCOPY_PHASE_STRIP = NO;
\t\t\t\tCURRENT_PROJECT_VERSION = 1;
\t\t\t\tDEVELOPMENT_TEAM = "";
\t\t\t\tENABLE_STRICT_OBJC_MSGSEND = YES;
\t\t\t\tGCC_C_LANGUAGE_STANDARD = gnu11;
\t\t\t\tGCC_NO_COMMON_BLOCKS = YES;
\t\t\t\tGCC_WARN_64_TO_32_BIT_CONVERSION = YES;
\t\t\t\tGCC_WARN_ABOUT_RETURN_TYPE = YES_ERROR;
\t\t\t\tGCC_WARN_UNDECLARED_SELECTOR = YES;
\t\t\t\tGCC_WARN_UNINITIALIZED_AUTOS = YES_AGGRESSIVE;
\t\t\t\tGCC_WARN_UNUSED_FUNCTION = YES;
\t\t\t\tGCC_WARN_UNUSED_VARIABLE = YES;
\t\t\t\tIPHONEOS_DEPLOYMENT_TARGET = {deployment};
\t\t\t\tMARKETING_VERSION = 1.0;
\t\t\t\tMTL_FAST_MATH = YES;
\t\t\t\tPRODUCT_NAME = "$(TARGET_NAME)";
\t\t\t\tSDKROOT = iphoneos;
\t\t\t\tSWIFT_STRICT_CONCURRENCY = minimal;
\t\t\t\tSWIFT_VERSION = {swift};
\t\t\t\tTARGETED_DEVICE_FAMILY = "1,2";"""

    def project_config(name: str, debug: bool) -> str:
        entries: dict[str, str] = {}
        order: list[str] = []
        for raw in shared_project_settings.split("\n"):
            key = raw.strip().split(" = ", 1)[0]
            if key not in entries:
                order.append(key)
            entries[key] = raw

        def set_value(key: str, value: str) -> None:
            if key not in entries:
                order.append(key)
            entries[key] = f"\t\t\t\t{key} = {value};"

        set_value("DEBUG_INFORMATION_FORMAT", "dwarf" if debug else "dwarf-with-dsym")
        if debug:
            set_value("ENABLE_TESTABILITY", "YES")
            set_value("GCC_DYNAMIC_NO_PIC", "NO")
            set_value("GCC_OPTIMIZATION_LEVEL", "0")
            set_value("GCC_PREPROCESSOR_DEFINITIONS", '(\n\t\t\t\t\t"$(inherited)",\n\t\t\t\t\t"DEBUG=1",\n\t\t\t\t)')
            set_value("MTL_ENABLE_DEBUG_INFO", "INCLUDE_SOURCE")
            set_value("ONLY_ACTIVE_ARCH", "YES")
            set_value("SWIFT_ACTIVE_COMPILATION_CONDITIONS", "DEBUG")
            set_value("SWIFT_OPTIMIZATION_LEVEL", '"-Onone"')
        else:
            set_value("ENABLE_NS_ASSERTIONS", "NO")
            set_value("MTL_ENABLE_DEBUG_INFO", "NO")
            set_value("SWIFT_COMPILATION_MODE", "wholemodule")
            set_value("SWIFT_OPTIMIZATION_LEVEL", '"-O"')

        body = "\n".join(entries[k] for k in order)
        body = body.replace("{deployment}", DEPLOYMENT_TARGET).replace("{swift}", SWIFT_VERSION)
        return "\n".join(
            [
                f"\t\t{proj_debug_id if debug else proj_release_id} /* {name} */ = {{",
                "\t\t\tisa = XCBuildConfiguration;",
                "\t\t\tbuildSettings = {",
                body,
                "\t\t\t};",
                f"\t\t\tname = {name};",
                "\t\t};",
            ]
        )

    def app_config(name: str, debug: bool) -> str:
        settings = {
            "ASSETCATALOG_COMPILER_APPICON_NAME": "AppIcon",
            "ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME": "AccentColor",
            "CODE_SIGN_IDENTITY": '"iPhone Developer"',
            "CODE_SIGN_STYLE": "Automatic",
            "DEVELOPMENT_TEAM": '""',
            "GENERATE_INFOPLIST_FILE": "NO",
            "INFOPLIST_FILE": f"{APP_TARGET}/Info.plist",
            "INFOPLIST_KEY_UIApplicationSceneManifest_Generation": "YES",
            "INFOPLIST_KEY_UIApplicationSupportsIndirectInputEvents": "YES",
            "INFOPLIST_KEY_UISupportedInterfaceOrientations_iPad": '"UIInterfaceOrientationPortrait UIInterfaceOrientationPortraitUpsideDown"',
            "INFOPLIST_KEY_UISupportedInterfaceOrientations_iPhone": "UIInterfaceOrientationPortrait",
            "LD_RUNPATH_SEARCH_PATHS": '(\n\t\t\t\t\t"$(inherited)",\n\t\t\t\t\t"@executable_path/Frameworks",\n\t\t\t\t)',
            "PRODUCT_BUNDLE_IDENTIFIER": f"{BUNDLE_PREFIX}.{APP_TARGET}",
            "PRODUCT_NAME": APP_TARGET,
            "SDKROOT": "iphoneos",
            "TARGETED_DEVICE_FAMILY": '"1,2"',
        }
        body = "\n".join(f"\t\t\t\t{k} = {v};" for k, v in settings.items())
        return "\n".join(
            [
                f"\t\t{app_debug_id if debug else app_release_id} /* {name} */ = {{",
                "\t\t\tisa = XCBuildConfiguration;",
                "\t\t\tbuildSettings = {",
                body,
                "\t\t\t};",
                f"\t\t\tname = {name};",
                "\t\t};",
            ]
        )

    def test_config(name: str, debug: bool) -> str:
        settings = {
            "BUNDLE_LOADER": '"$(TEST_HOST)"',
            "CODE_SIGN_STYLE": "Automatic",
            "DEVELOPMENT_TEAM": '""',
            "GENERATE_INFOPLIST_FILE": "YES",
            "LD_RUNPATH_SEARCH_PATHS": '(\n\t\t\t\t\t"$(inherited)",\n\t\t\t\t\t"@executable_path/Frameworks",\n\t\t\t\t\t"@loader_path/Frameworks",\n\t\t\t\t)',
            "PRODUCT_BUNDLE_IDENTIFIER": f"{BUNDLE_PREFIX}.{TEST_TARGET}",
            "PRODUCT_NAME": TEST_TARGET,
            "SDKROOT": "iphoneos",
            "TARGETED_DEVICE_FAMILY": '"1,2"',
            "TEST_HOST": f'"$(BUILT_PRODUCTS_DIR)/{APP_TARGET}.app/{APP_TARGET}"',
        }
        body = "\n".join(f"\t\t\t\t{k} = {v};" for k, v in settings.items())
        return "\n".join(
            [
                f"\t\t{test_debug_id if debug else test_release_id} /* {name} */ = {{",
                "\t\t\tisa = XCBuildConfiguration;",
                "\t\t\tbuildSettings = {",
                body,
                "\t\t\t};",
                f"\t\t\tname = {name};",
                "\t\t};",
            ]
        )

    out: list[str] = []
    out.append("// !$*UTF8*$!")
    out.append("{")
    out.append("\tarchiveVersion = 1;")
    out.append("\tclasses = {")
    out.append("\t};")
    out.append("\tobjectVersion = 77;")
    out.append("\tobjects = {")
    out.append("")
    out.append("/* Begin PBXBuildFile section */")
    out.extend(sorted(build_files))
    out.append("/* End PBXBuildFile section */")
    out.append("")
    out.append("/* Begin PBXContainerItemProxy section */")
    out.append(f"\t\t{proxy_id} /* PBXContainerItemProxy */ = {{")
    out.append("\t\t\tisa = PBXContainerItemProxy;")
    out.append(f"\t\t\tcontainerPortal = {project_id} /* Project object */;")
    out.append("\t\t\tproxyType = 1;")
    out.append(f"\t\t\tremoteGlobalIDString = {app_target_id};")
    out.append(f"\t\t\tremoteInfo = {APP_TARGET};")
    out.append("\t\t};")
    out.append("/* End PBXContainerItemProxy section */")
    out.append("")
    out.append("/* Begin PBXFileReference section */")
    out.extend(sorted(file_refs))
    out.append(f"\t\t{app_product_id} /* {APP_TARGET}.app */ = {{isa = PBXFileReference; explicitFileType = wrapper.application; includeInIndex = 0; path = {APP_TARGET}.app; sourceTree = BUILT_PRODUCTS_DIR; }};")
    out.append(f"\t\t{test_product_id} /* {TEST_TARGET}.xctest */ = {{isa = PBXFileReference; explicitFileType = wrapper.cfbundle; includeInIndex = 0; path = {TEST_TARGET}.xctest; sourceTree = BUILT_PRODUCTS_DIR; }};")
    out.append("/* End PBXFileReference section */")
    out.append("")
    out.append("/* Begin PBXGroup section */")
    out.extend(group_entries)
    out.append("/* End PBXGroup section */")
    out.append("")
    out.append("/* Begin PBXNativeTarget section */")
    out.append(f"\t\t{app_target_id} /* {APP_TARGET} */ = {{")
    out.append("\t\t\tisa = PBXNativeTarget;")
    out.append(f"\t\t\tbuildConfigurationList = {app_cfg_list_id} /* Build configuration list for PBXNativeTarget \"{APP_TARGET}\" */;")
    out.append("\t\t\tbuildPhases = (")
    out.append(f"\t\t\t\t{app_sources_phase} /* Sources */,")
    out.append(f"\t\t\t\t{app_resources_phase} /* Resources */,")
    out.append("\t\t\t);")
    out.append("\t\t\tbuildRules = (")
    out.append("\t\t\t);")
    out.append("\t\t\tdependencies = (")
    out.append("\t\t\t);")
    out.append(f"\t\t\tname = {APP_TARGET};")
    out.append("\t\t\tpackageProductDependencies = (")
    out.append("\t\t\t);")
    out.append(f"\t\t\tproductName = {APP_TARGET};")
    out.append(f"\t\t\tproductReference = {app_product_id} /* {APP_TARGET}.app */;")
    out.append("\t\t\tproductType = \"com.apple.product-type.application\";")
    out.append("\t\t};")
    out.append(f"\t\t{test_target_id} /* {TEST_TARGET} */ = {{")
    out.append("\t\t\tisa = PBXNativeTarget;")
    out.append(f"\t\t\tbuildConfigurationList = {test_cfg_list_id} /* Build configuration list for PBXNativeTarget \"{TEST_TARGET}\" */;")
    out.append("\t\t\tbuildPhases = (")
    out.append(f"\t\t\t\t{test_sources_phase} /* Sources */,")
    out.append("\t\t\t);")
    out.append("\t\t\tbuildRules = (")
    out.append("\t\t\t);")
    out.append("\t\t\tdependencies = (")
    out.append(f"\t\t\t\t{dependency_id} /* PBXTargetDependency */,")
    out.append("\t\t\t);")
    out.append(f"\t\t\tname = {TEST_TARGET};")
    out.append("\t\t\tpackageProductDependencies = (")
    out.append("\t\t\t);")
    out.append(f"\t\t\tproductName = {TEST_TARGET};")
    out.append(f"\t\t\tproductReference = {test_product_id} /* {TEST_TARGET}.xctest */;")
    out.append("\t\t\tproductType = \"com.apple.product-type.bundle.unit-test\";")
    out.append("\t\t};")
    out.append("/* End PBXNativeTarget section */")
    out.append("")
    out.append("/* Begin PBXProject section */")
    out.append(f"\t\t{project_id} /* Project object */ = {{")
    out.append("\t\t\tisa = PBXProject;")
    out.append("\t\t\tattributes = {")
    out.append("\t\t\t\tBuildIndependentTargetsInParallel = YES;")
    out.append("\t\t\t\tLastUpgradeCheck = 1500;")
    out.append("\t\t\t\tTargetAttributes = {")
    out.append(f"\t\t\t\t\t{app_target_id} = {{")
    out.append("\t\t\t\t\t\tDevelopmentTeam = \"\";")
    out.append("\t\t\t\t\t\tProvisioningStyle = Automatic;")
    out.append("\t\t\t\t\t};")
    out.append(f"\t\t\t\t\t{test_target_id} = {{")
    out.append("\t\t\t\t\t\tDevelopmentTeam = \"\";")
    out.append("\t\t\t\t\t\tProvisioningStyle = Automatic;")
    out.append("\t\t\t\t\t};")
    out.append("\t\t\t\t};")
    out.append("\t\t\t};")
    out.append(f"\t\t\tbuildConfigurationList = {proj_cfg_list_id} /* Build configuration list for PBXProject \"{PROJECT_NAME}\" */;")
    out.append("\t\t\tdevelopmentRegion = \"zh-Hant\";")
    out.append("\t\t\thasScannedForEncodings = 0;")
    out.append("\t\t\tknownRegions = (")
    out.append("\t\t\t\tBase,")
    out.append("\t\t\t\t\"zh-Hant\",")
    out.append("\t\t\t);")
    out.append(f"\t\t\tmainGroup = {main_group_id};")
    out.append("\t\t\tminimizedProjectReferenceProxies = 1;")
    out.append("\t\t\tpreferredProjectObjectVersion = 77;")
    out.append(f"\t\t\tproductRefGroup = {products_group_id} /* Products */;")
    out.append("\t\t\tprojectDirPath = \"\";")
    out.append("\t\t\tprojectRoot = \"\";")
    out.append("\t\t\ttargets = (")
    out.append(f"\t\t\t\t{app_target_id} /* {APP_TARGET} */,")
    out.append(f"\t\t\t\t{test_target_id} /* {TEST_TARGET} */,")
    out.append("\t\t\t);")
    out.append("\t\t};")
    out.append("/* End PBXProject section */")
    out.append("")
    out.append("/* Begin PBXResourcesBuildPhase section */")
    out.append(f"\t\t{app_resources_phase} /* Resources */ = {{")
    out.append("\t\t\tisa = PBXResourcesBuildPhase;")
    out.append("\t\t\tbuildActionMask = 2147483647;")
    out.append("\t\t\tfiles = (")
    out.extend(resource_phase_app)
    out.append("\t\t\t);")
    out.append("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    out.append("\t\t};")
    out.append("/* End PBXResourcesBuildPhase section */")
    out.append("")
    out.append("/* Begin PBXSourcesBuildPhase section */")
    out.append(f"\t\t{test_sources_phase} /* Sources */ = {{")
    out.append("\t\t\tisa = PBXSourcesBuildPhase;")
    out.append("\t\t\tbuildActionMask = 2147483647;")
    out.append("\t\t\tfiles = (")
    out.extend(source_phase_tests)
    out.append("\t\t\t);")
    out.append("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    out.append("\t\t};")
    out.append(f"\t\t{app_sources_phase} /* Sources */ = {{")
    out.append("\t\t\tisa = PBXSourcesBuildPhase;")
    out.append("\t\t\tbuildActionMask = 2147483647;")
    out.append("\t\t\tfiles = (")
    out.extend(source_phase_app)
    out.append("\t\t\t);")
    out.append("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    out.append("\t\t};")
    out.append("/* End PBXSourcesBuildPhase section */")
    out.append("")
    out.append("/* Begin PBXTargetDependency section */")
    out.append(f"\t\t{dependency_id} /* PBXTargetDependency */ = {{")
    out.append("\t\t\tisa = PBXTargetDependency;")
    out.append(f"\t\t\ttarget = {app_target_id} /* {APP_TARGET} */;")
    out.append(f"\t\t\ttargetProxy = {proxy_id} /* PBXContainerItemProxy */;")
    out.append("\t\t};")
    out.append("/* End PBXTargetDependency section */")
    out.append("")
    out.append("/* Begin XCBuildConfiguration section */")
    out.append(project_config("Debug", debug=True))
    out.append(project_config("Release", debug=False))
    out.append(app_config("Debug", debug=True))
    out.append(app_config("Release", debug=False))
    out.append(test_config("Debug", debug=True))
    out.append(test_config("Release", debug=False))
    out.append("/* End XCBuildConfiguration section */")
    out.append("")
    out.append("/* Begin XCConfigurationList section */")
    out.append(f"\t\t{app_cfg_list_id} /* Build configuration list for PBXNativeTarget \"{APP_TARGET}\" */ = {{")
    out.append("\t\t\tisa = XCConfigurationList;")
    out.append("\t\t\tbuildConfigurations = (")
    out.append(f"\t\t\t\t{app_debug_id} /* Debug */,")
    out.append(f"\t\t\t\t{app_release_id} /* Release */,")
    out.append("\t\t\t);")
    out.append("\t\t\tdefaultConfigurationIsVisible = 0;")
    out.append("\t\t\tdefaultConfigurationName = Release;")
    out.append("\t\t};")
    out.append(f"\t\t{proj_cfg_list_id} /* Build configuration list for PBXProject \"{PROJECT_NAME}\" */ = {{")
    out.append("\t\t\tisa = XCConfigurationList;")
    out.append("\t\t\tbuildConfigurations = (")
    out.append(f"\t\t\t\t{proj_debug_id} /* Debug */,")
    out.append(f"\t\t\t\t{proj_release_id} /* Release */,")
    out.append("\t\t\t);")
    out.append("\t\t\tdefaultConfigurationIsVisible = 0;")
    out.append("\t\t\tdefaultConfigurationName = Release;")
    out.append("\t\t};")
    out.append(f"\t\t{test_cfg_list_id} /* Build configuration list for PBXNativeTarget \"{TEST_TARGET}\" */ = {{")
    out.append("\t\t\tisa = XCConfigurationList;")
    out.append("\t\t\tbuildConfigurations = (")
    out.append(f"\t\t\t\t{test_debug_id} /* Debug */,")
    out.append(f"\t\t\t\t{test_release_id} /* Release */,")
    out.append("\t\t\t);")
    out.append("\t\t\tdefaultConfigurationIsVisible = 0;")
    out.append("\t\t\tdefaultConfigurationName = Release;")
    out.append("\t\t};")
    out.append("/* End XCConfigurationList section */")
    out.append("\t};")
    out.append(f"\trootObject = {project_id} /* Project object */;")
    out.append("}")
    return "\n".join(out) + "\n"


def build_scheme() -> str:
    app_target_id = uid("target:app")
    test_target_id = uid("target:tests")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Scheme
   LastUpgradeVersion = "1500"
   version = "1.7">
   <BuildAction
      parallelizeBuildables = "YES"
      buildImplicitDependencies = "YES"
      buildArchitectures = "Automatic"
      runPostActionsOnFailure = "NO">
      <BuildActionEntries>
         <BuildActionEntry
            buildForTesting = "YES"
            buildForRunning = "YES"
            buildForProfiling = "YES"
            buildForArchiving = "YES"
            buildForAnalyzing = "YES">
            <BuildableReference
               BuildableIdentifier = "primary"
               BlueprintIdentifier = "{app_target_id}"
               BuildableName = "{APP_TARGET}.app"
               BlueprintName = "{APP_TARGET}"
               ReferencedContainer = "container:{PROJECT_NAME}.xcodeproj">
            </BuildableReference>
         </BuildActionEntry>
      </BuildActionEntries>
   </BuildAction>
   <TestAction
      buildConfiguration = "Debug"
      selectedDebuggerIdentifier = "Xcode.DebuggerFoundation.Debugger.LLDB"
      selectedLauncherIdentifier = "Xcode.DebuggerFoundation.Launcher.LLDB"
      shouldUseLaunchSchemeArgsEnv = "YES"
      codeCoverageEnabled = "YES"
      onlyGenerateCoverageForSpecifiedTargets = "NO">
      <MacroExpansion>
         <BuildableReference
            BuildableIdentifier = "primary"
            BlueprintIdentifier = "{app_target_id}"
            BuildableName = "{APP_TARGET}.app"
            BlueprintName = "{APP_TARGET}"
            ReferencedContainer = "container:{PROJECT_NAME}.xcodeproj">
         </BuildableReference>
      </MacroExpansion>
      <Testables>
         <TestableReference
            skipped = "NO"
            parallelizable = "NO">
            <BuildableReference
               BuildableIdentifier = "primary"
               BlueprintIdentifier = "{test_target_id}"
               BuildableName = "{TEST_TARGET}.xctest"
               BlueprintName = "{TEST_TARGET}"
               ReferencedContainer = "container:{PROJECT_NAME}.xcodeproj">
            </BuildableReference>
         </TestableReference>
      </Testables>
      <CommandLineArguments>
      </CommandLineArguments>
   </TestAction>
   <LaunchAction
      buildConfiguration = "Debug"
      selectedDebuggerIdentifier = "Xcode.DebuggerFoundation.Debugger.LLDB"
      selectedLauncherIdentifier = "Xcode.DebuggerFoundation.Launcher.LLDB"
      launchStyle = "0"
      useCustomWorkingDirectory = "NO"
      ignoresPersistentStateOnLaunch = "NO"
      debugDocumentVersioning = "YES"
      debugServiceExtension = "internal"
      allowLocationSimulation = "YES">
      <BuildableProductRunnable
         runnableDebuggingMode = "0">
         <BuildableReference
            BuildableIdentifier = "primary"
            BlueprintIdentifier = "{app_target_id}"
            BuildableName = "{APP_TARGET}.app"
            BlueprintName = "{APP_TARGET}"
            ReferencedContainer = "container:{PROJECT_NAME}.xcodeproj">
         </BuildableReference>
      </BuildableProductRunnable>
   </LaunchAction>
   <ProfileAction
      buildConfiguration = "Release"
      shouldUseLaunchSchemeArgsEnv = "YES"
      savedToolIdentifier = ""
      useCustomWorkingDirectory = "NO"
      debugDocumentVersioning = "YES">
      <BuildableProductRunnable
         runnableDebuggingMode = "0">
         <BuildableReference
            BuildableIdentifier = "primary"
            BlueprintIdentifier = "{app_target_id}"
            BuildableName = "{APP_TARGET}.app"
            BlueprintName = "{APP_TARGET}"
            ReferencedContainer = "container:{PROJECT_NAME}.xcodeproj">
         </BuildableReference>
      </BuildableProductRunnable>
   </ProfileAction>
   <AnalyzeAction
      buildConfiguration = "Debug">
   </AnalyzeAction>
   <ArchiveAction
      buildConfiguration = "Release"
      revealArchiveInOrganizer = "YES">
   </ArchiveAction>
</Scheme>
"""


def main() -> None:
    project_dir = ROOT / f"{PROJECT_NAME}.xcodeproj"
    scheme_dir = project_dir / "xcshareddata" / "xcschemes"
    workspace_dir = project_dir / "project.xcworkspace"
    scheme_dir.mkdir(parents=True, exist_ok=True)
    workspace_dir.mkdir(parents=True, exist_ok=True)

    (project_dir / "project.pbxproj").write_text(build_pbxproj(), encoding="utf-8")
    (scheme_dir / f"{PROJECT_NAME}.xcscheme").write_text(build_scheme(), encoding="utf-8")
    (workspace_dir / "contents.xcworkspacedata").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<Workspace\n   version = "1.0">\n   <FileRef\n      location = "self:">\n   </FileRef>\n</Workspace>\n',
        encoding="utf-8",
    )
    print(f"generated {project_dir}")


if __name__ == "__main__":
    main()
