import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// 签名材料只从环境变量读取，绝不提交到仓库。
// CI 由 GitHub Actions Secrets 注入，本地发布构建也需自行设置。
val releaseKeystorePath = System.getenv("NEKOCLICK_KEYSTORE_FILE")
val releaseStorePassword = System.getenv("NEKOCLICK_KEYSTORE_PASSWORD")
val releaseKeyAlias = System.getenv("NEKOCLICK_KEY_ALIAS")
val releaseKeyPassword = System.getenv("NEKOCLICK_KEY_PASSWORD")
val releaseKeystoreReady =
    listOf(releaseKeystorePath, releaseStorePassword, releaseKeyAlias, releaseKeyPassword)
        .all { !it.isNullOrBlank() } && file(releaseKeystorePath!!).isFile

if (!releaseKeystoreReady) {
    logger.warn(
        "未配置 release 签名环境变量（NEKOCLICK_KEYSTORE_*），" +
            "release 构建会回退到 debug 签名，不能用于发布。"
    )
}

android {
    namespace = "com.shikaraw.nekoclick"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.shikaraw.nekoclick"
        minSdk = 26
        targetSdk = 35
        versionCode = 2
        versionName = "0.1.1"
    }

    signingConfigs {
        if (releaseKeystoreReady) {
            create("release") {
                storeFile = file(releaseKeystorePath!!)
                storePassword = releaseStorePassword
                keyAlias = releaseKeyAlias
                keyPassword = releaseKeyPassword
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            isShrinkResources = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            signingConfig = if (releaseKeystoreReady) {
                signingConfigs.getByName("release")
            } else {
                // 仅供本地调试；发布构建必须配置 NEKOCLICK_KEYSTORE_*。
                signingConfigs.getByName("debug")
            }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.16.0")
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.9.0")
    implementation("androidx.compose.ui:ui:1.7.8")
    implementation("androidx.compose.ui:ui-tooling-preview:1.7.8")
    implementation("androidx.compose.material3:material3:1.3.1")
    implementation("androidx.compose.material:material-icons-extended:1.7.8")

    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
    debugImplementation("androidx.compose.ui:ui-tooling:1.7.8")
}
