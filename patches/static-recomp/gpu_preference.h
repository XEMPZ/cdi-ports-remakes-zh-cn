/* Shared by all four D3D11 presenters. Include after the D3D and LOG headers. */
#pragma once
#include <dxgi1_6.h>
#include <stdlib.h>
#include <wchar.h>

static IDXGIAdapter *preferred_gpu(void) {
    const wchar_t *name = _wgetenv(L"CDI_GPU");
    if (name && !*name) name = NULL;
    if (name && !_wcsicmp(name, L"default")) return NULL;
    IDXGIFactory1 *factory = NULL;
    if (FAILED(CreateDXGIFactory1(&IID_IDXGIFactory1, (void **)&factory))) return NULL;
    IDXGIFactory6 *ranked = NULL;
    IDXGIFactory1_QueryInterface(factory, &IID_IDXGIFactory6, (void **)&ranked);
    IDXGIAdapter1 *choice = NULL;
    SIZE_T largest = 0;
    for (UINT i = 0; ; i++) {
        IDXGIAdapter1 *ad = NULL;
        HRESULT hr = ranked
            ? IDXGIFactory6_EnumAdapterByGpuPreference(ranked, i,
                DXGI_GPU_PREFERENCE_HIGH_PERFORMANCE, &IID_IDXGIAdapter1, (void **)&ad)
            : IDXGIFactory1_EnumAdapters1(factory, i, &ad);
        if (FAILED(hr)) break;
        DXGI_ADAPTER_DESC1 desc;
        if (FAILED(IDXGIAdapter1_GetDesc1(ad, &desc)) ||
            (desc.Flags & (DXGI_ADAPTER_FLAG_SOFTWARE | DXGI_ADAPTER_FLAG_REMOTE))) {
            IDXGIAdapter1_Release(ad);
            continue;
        }
        int match = name && wcsstr(desc.Description, name);
        /* On older systems without DXGI 1.6, prefer dedicated video memory. */
        if (match || !choice || (!ranked && desc.DedicatedVideoMemory > largest)) {
            if (choice) IDXGIAdapter1_Release(choice);
            choice = ad;
            largest = desc.DedicatedVideoMemory;
            if (match || (!name && ranked)) break;
        } else {
            IDXGIAdapter1_Release(ad);
        }
    }
    if (ranked) IDXGIFactory6_Release(ranked);
    IDXGIFactory1_Release(factory);
    if (choice) {
        DXGI_ADAPTER_DESC1 desc;
        if (SUCCEEDED(IDXGIAdapter1_GetDesc1(choice, &desc)))
            LOG("DXGI selected: %ls (vendor %04x, device %04x)",
                desc.Description, desc.VendorId, desc.DeviceId);
    }
    return (IDXGIAdapter *)choice;
}

static HRESULT create_game_device(DXGI_SWAP_CHAIN_DESC sd, const D3D_FEATURE_LEVEL *fl,
                                  UINT n, IDXGISwapChain **chain, ID3D11Device **device,
                                  ID3D11DeviceContext **context) {
    IDXGIAdapter *ad = preferred_gpu();
    for (;;) {
        D3D_DRIVER_TYPE type = ad ? D3D_DRIVER_TYPE_UNKNOWN : D3D_DRIVER_TYPE_HARDWARE;
        DXGI_SWAP_CHAIN_DESC options = sd;
        HRESULT hr = D3D11CreateDeviceAndSwapChain(ad, type, NULL, 0, fl, n,
            D3D11_SDK_VERSION, &options, chain, device, NULL, context);
        if (FAILED(hr)) {
            options.SwapEffect = DXGI_SWAP_EFFECT_DISCARD;
            options.BufferCount = 1;
            hr = D3D11CreateDeviceAndSwapChain(ad, type, NULL, 0, fl, n,
                D3D11_SDK_VERSION, &options, chain, device, NULL, context);
        }
        if (!ad) return hr;
        IDXGIAdapter_Release(ad);
        if (SUCCEEDED(hr)) return hr;
        LOG("DXGI preferred GPU failed (%08lx), trying system default", (unsigned long)hr);
        ad = NULL;
    }
}
