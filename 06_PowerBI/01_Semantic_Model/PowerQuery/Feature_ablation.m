let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_feature_ablation.csv"), [Delimiter=",", Columns=17, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Model", type text}, {"FeatureSet", type text}, {"Accuracy", type number}, {"BalancedAccuracy", type number}, {"Precision", type number}, {"Recall", type number}, {"MacroF1", type number}, {"ROC_AUC", type number}, {"AveragePrecision", type number}, {"Brier", type number}, {"Confusion", type text}, {"MAE", type number}, {"RMSE", type number}, {"MedianAE", type number}, {"R2", type number}, {"Bias", type number}}, "en-US")
in
    Typed
