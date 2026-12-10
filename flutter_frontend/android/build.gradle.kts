allprojects {
    repositories {
        google()
        mavenCentral()
    }
}

val newBuildDir: Directory = rootProject.layout.buildDirectory.dir("../../build").get()
rootProject.layout.buildDirectory.value(newBuildDir)

subprojects {
    val newSubprojectBuildDir: Directory = newBuildDir.dir(project.name)
    project.layout.buildDirectory.value(newSubprojectBuildDir)
}
// Плагины берут NDK из Flutter по умолчанию (28.x, ~700 МБ); используем уже установленный 27.
// Там же задаём build-tools и минимальный compileSdk: connectivity_plus и
// flutter_secure_storage просят SDK 34, которого в SDK нет, а докачать его нельзя
// (загрузка с dl.google.com обрывается). 35 установлен полностью и совместим.
subprojects {
    afterEvaluate {
        extensions.findByName("android")?.let { ext ->
            val android = ext as com.android.build.gradle.BaseExtension
            android.ndkVersion = "27.0.12077973"
            android.buildToolsVersion = "35.0.0"
            val sdk = android.compileSdkVersion?.removePrefix("android-")?.toIntOrNull() ?: 0
            if (sdk < 35) android.compileSdkVersion(35)
        }
    }
}
subprojects {
    project.evaluationDependsOn(":app")
}

tasks.register<Delete>("clean") {
    delete(rootProject.layout.buildDirectory)
}
