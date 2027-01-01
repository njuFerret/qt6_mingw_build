###################################################################################
#
# vulkanSDK v3.3.0 
#
# USAGE:
#     include($$clean_path($$[QT_INSTALL_PREFIX]/../3rdParty/vulkan/vulkan.pri))
#
###################################################################################

SDK = vulkan
SDK_DIR = $$clean_path($$[QT_INSTALL_PREFIX]/../3rdParty/$${SDK})

INCLUDEPATH += $${SDK_DIR}/Include
LIBS += -L$${SDK_DIR}/Lib
LIBS += -l$${SDK}-1

version=$$cat($$SDK_DIR/version.txt, blob)
isEmpty(version){
    message("[ $${SDK}  ] unknown version loaded" )
} else {
    message("[ $${SDK}  ] v.$${version} loaded" )
}
