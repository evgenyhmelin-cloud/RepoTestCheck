"""
Function to check if geometric entities in a file geodatabase are outside a shapefile boundary.
"""
import json
import os
from osgeo import ogr, osr
from datetime import datetime



def check_geometries_outside(gdb_path,shapefile_path):
    """
    Check if geometric entities in a file geodatabase are outside a shapefile boundary.
    
    Args:
        gdb_path (str): Path to the ESRI file geodatabase (.gdb)
        shapefile_path (str): Path to the shapefile (.shp)
    
    Returns:
        list: List of dictionaries containing layer name and object ID for entities outside the boundary
    """

    # Lists to store features outside the border and not valid
    FeaturesOutside = []
    # List to store features not valid
    FeaturesNotValid = []
    
    # Open the shapefile to get its boundary
    shapefile_ds = ogr.Open(shapefile_path)
    if shapefile_ds is None:
        raise ValueError(f"Could not open shapefile: {shapefile_path}")
    
    shapefile_layer = shapefile_ds.GetLayer()
    
    # Create a union geometry from all features in the shapefile
    shapefile_geom = None
    for feature in shapefile_layer:
        geom = feature.GetGeometryRef()
        if geom is not None:
            if shapefile_geom is None:
                shapefile_geom = geom.Clone()
            else:
                shapefile_geom = shapefile_geom.Union(geom)
    
    if shapefile_geom is None:
        shapefile_ds = None
        raise ValueError("Shapefile has no valid geometries")
    
    # Get the spatial reference of the shapefile
    shapefile_srs = shapefile_layer.GetSpatialRef()
    
    # Open the file geodatabase
    gdb_driver = ogr.GetDriverByName("OpenFileGDB")
    if gdb_driver is None:
        shapefile_ds = None
        raise ValueError("OpenFileGDB driver not available. Make sure GDAL is properly installed.")
    
    gdb_ds = gdb_driver.Open(gdb_path)
    if gdb_ds is None:
        shapefile_ds = None
        raise ValueError(f"Could not open geodatabase: {gdb_path}")
    

    # Iterate through each layer in the geodatabase
    layer_count = gdb_ds.GetLayerCount()
    for i in range(layer_count):
        layer = gdb_ds.GetLayerByIndex(i)
        layer_name = layer.GetName()
        
        # Get the spatial reference of the layer
        layer_srs = layer.GetSpatialRef()
        
        # Transform shapefile geometry to layer's SRS if needed
        # Note: We need to clone the geometry before transforming for each layer
        layer_shapefile_geom = shapefile_geom.Clone()
        if layer_srs and shapefile_srs and not layer_srs.IsSame(shapefile_srs):
            transform = osr.CoordinateTransformation(shapefile_srs, layer_srs)
            layer_shapefile_geom.Transform(transform)
        
        # Get the object ID field name (usually FID or OBJECTID)
        layer_defn = layer.GetLayerDefn()
        objectid_field_name = None
        
        # Try common object ID field names
        for field_idx in range(layer_defn.GetFieldCount()):
            field_name = layer_defn.GetFieldDefn(field_idx).GetName()
            if field_name.upper() in ['OBJECTID', 'FID', 'OID', 'ID']:
                objectid_field_name = field_name
                break
        
        # If no object ID field found, use FID
        if objectid_field_name is None:
           objectid_field_name = "FID"
        
        # Check each feature in the layer
        layer.ResetReading()
        for feature in layer:
            geom = feature.GetGeometryRef()
            
            if geom is not None:
                # Check if geometry is outside the shapefile boundary
                # We check if the shapefile geometry does NOT contain the feature geometry
                if not layer_shapefile_geom.Contains(geom):
                    # Get the object ID value
                    if objectid_field_name == "FID":
                        objectid_value = feature.GetFID()
                    else:
                        objectid_value = feature.GetField(objectid_field_name)
                    
                    # Add to FeaturesOutside
                    FeaturesOutside.append({
                        'layer_name': layer_name,
                        'object_id': objectid_value
                    })


                # Check if the geometry is not valid and add to FeaturesNotValid
                if not geom.IsValid():
                    # Get the object ID value
                    if objectid_field_name == "FID":
                        objectid_value = feature.GetFID()
                    else:
                        objectid_value = feature.GetField(objectid_field_name)
                    
                    # Add to FeaturesNotValid
                    FeaturesNotValid.append({
                        'layer_name': layer_name,
                        'object_id': objectid_value
                    })
          

        # Check if the geometry is not val

    #Creates a JSON file named output.json in the specified directory with the provided values.

    DirPath = os.path.dirname(gdb_path)
    # Create directory if it doesn't exist
    os.makedirs(DirPath, exist_ok=True)
    
    # Get today's date in YYYY-MM-DD format
    today_date = datetime.now().strftime("%Y-%m-%d")

    # Determine if all coordinates are in Israel
    if len(FeaturesOutside) > 0:
        coordinates_in = "error"
    else:
        coordinates_in = "correct"   

    # Determine if all geometries are valid
    if len(FeaturesNotValid) > 0:
        geometries_valid = "error"
    else:
        geometries_valid = "correct"   

    # Create the data dictionary
    data = {
        "File_name": os.path.basename(gdb_path),
        "Date": today_date,
        "Number_of_layers":layer_count,
        "Checking_if_all_coordinates_inside_border": coordinates_in,
        "List_of_features_outside_the_border": FeaturesOutside,
        "Checking_if_all_geometries_are_valid": geometries_valid,
        "List_of_features_not_valid": FeaturesNotValid,
    }

    # Construct the output file path
    output_file_path = os.path.join(DirPath, "output.json")
    
    # Write the JSON file
    with open(output_file_path, 'w', encoding='utf-8') as json_file:
        json.dump(data, json_file, indent=4, ensure_ascii=False)
    
    # Clean up
    gdb_ds = None
    shapefile_ds = None
    
    return FeaturesNotValid


if __name__ == "__main__":
    # Example usage
    # Replace these paths with your actual file paths
    gdb_path = r"C:\Evgeny\Open_source_application\Main\GisData\GDB\GDB_Data_in.gdb"
    shapefile_path = r"C:\Evgeny\Open_source_application\Main\GisData\BorderTest\BorderTest.shp"
    
    try:
        results = check_geometries_outside(gdb_path, shapefile_path)
        
        print(f"Found {len(results)} entities outside the shapefile boundary:")
        print("-" * 60)
        
        for result in results:
            print(f"Layer: {result['layer_name']}, Object ID: {result['object_id']}")
        
        # Print as list of dictionaries
        print("\n" + "=" * 60)
        print("Results as list of dictionaries:")
        print(results)
        
    except Exception as e:
        print(f"Error: {str(e)}")