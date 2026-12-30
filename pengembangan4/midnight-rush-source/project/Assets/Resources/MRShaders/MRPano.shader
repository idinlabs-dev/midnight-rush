Shader "MidnightRush/V5/Pano"
{
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "MRSkyUv.cginc"
            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; };
            v2f vert(float4 v : POSITION) { v2f o; o.pos = TransformObjectToHClip(v.xyz); o.dir = v.xyz; return o; }
            float4 frag(v2f i) : SV_Target
            {
                float3 c = MRSkySample(i.dir, 0);
                #ifdef UNITY_COLORSPACE_GAMMA
                c = sqrt(c);
                #endif
                return float4(c, 1);
            }
            ENDHLSL
        }
    }
}
