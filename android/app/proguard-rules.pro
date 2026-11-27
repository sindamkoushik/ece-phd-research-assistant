# Keep Kotlinx Serialization models & Retrofit interfaces
-keepattributes *Annotation*, InnerClasses
-dontnote kotlinx.serialization.AnnotationsKt
-keepclassmembers class kotlinx.serialization.json.** { *** Companion; }
-keepclasseswithmembers class kotlinx.serialization.json.** { kotlinx.serialization.KSerializer serializer(...); }
-keep,includedescriptorclasses class com.ecephd.researchassistant.data.model.**$$serializer { *; }
-keepclassmembers class com.ecephd.researchassistant.data.model.** { *** Companion; }
-keepclasseswithmembers class com.ecephd.researchassistant.data.model.** { kotlinx.serialization.KSerializer serializer(...); }
-keepattributes Signature, Exceptions
-keep interface com.ecephd.researchassistant.data.remote.ApiService { *; }
